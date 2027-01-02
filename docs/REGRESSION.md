# 回歸防線對照表（regression-guard）

> 修好的問題不要再壞回來。每個問題編號都要有一支抓得到它的自動測試；
> 還沒有測試的，寫明原因與補法。對照表有缺（編號漏列、測試檔不存在），
> `tests/unit/regression.test.ts` 會失敗，`npm run check` 過不了，不能部署。
> 最後盤點：2027-01-01（問題 1–95、97～102、106～111；103～105 在別的分支；96 預留給店面建模的門口；90～93 的測試是另一條分支加的，這次沒做改壞驗證）。把問題放回去看測試會不會失敗；沒做這一步的是 22（只有瀏覽器測試）、
> 42（弱）、59、80、95（沒有測試）、68（不改）、94（測試只擋惡化）。

## 規則

1. 修一個問題，就加一支抓得到它的測試，並在這張表登記。
2. 新測試要驗證過：把 bug 放回去時測試必須失敗，修好後通過。
3. 快速測試進 `npm run check`；慢速（真瀏覽器、整局實玩）進
   `npm run check:full`。部署前這份程式要完整通過過一次並回報總時間（見下面「各階段跑什麼」）。
4. 情境覆蓋：舊存檔、舊網址／邀請連結、已開啟的舊頁面、直向／橫向、
   667×325、844×390、1–4 人、弱網路、斷線重連、每個開放關卡
   （新關卡開放時自動納入，見 `tests/unit/regression.test.ts` 的開放關卡檢查）。
5. 畫面類問題（文字溢出、重疊、圖示與實物不一致）先用幾何／版面計算測試守，
   守不住的寫明原因，改由截圖審查與真 iPhone 清單守。

## 各階段跑什麼

宇 2027-01-01：同一件事不要在不同階段重複測。指令由 `scripts/test-stage.mjs` 決定跑什麼，加 `--dry-run` 只列不跑。

| 階段 | 指令 | 跑什麼 |
|---|---|---|
| 改單一關卡 | `npm run check:level -- 2-3` | 文件、格式、型別、全部單元測試、建置與大小；瀏覽器只跑名稱有 2-3 的測試和 2-3 整關實玩 |
| 合併 | `npm run check:merge`（可加關卡 `-- 2-3`） | `npm run check` 全部；瀏覽器跑 `play`、`next-level`、`pause-quit`、`shop-load`、`update`，加這次動到的關卡 |
| 部署前 | `npm run check:deploy` | 這份程式有完整通過的紀錄就不重跑，只做線上檢查和玩家紀錄比對；沒有就跑 `check:full` |

- 完整檢查（`npm run check:full`）＝`npm run check`＋整套瀏覽器測試。全部通過且工作區乾淨才寫紀錄（這台電腦的 `~/.cache/messy-pot/passed/`）。
- 「同一份程式」：git 追蹤的每個檔案和 Node 主版本都相同。只有 `.md`（`docs/RELEASES.md` 除外，它會建置進遊戲）和 `docs/` 裡的圖片不算。
- 改到共用程式（不只是那一關的資料、模型、文件和測試），`check:level` 會自動改跑合併階段。
- 單元測試很多是一條測完全部關卡，分不出單一關卡，所以仍跑全部；省下的是伺服器和瀏覽器測試。
- 關卡資料都在 `src/shared/levels/data.ts`，`check:merge` 看檔名認不出動到哪一關，要自己加在指令後面。
- 瀏覽器沒開起來造成的失敗，只重跑那一個；真的測試失敗不能靠重跑放行。

## 對照表

| 編號 | 問題 | 防復發測試 | 涵蓋 | 狀態／沒測試的原因 |
|---|---|---|---|---|
| 1 | 沒做好的地圖也能點進去 | `tests/server/release.test.ts`、`tests/unit/levels.test.ts` | 鎖住關卡伺服器擋、選關顯示即將開放 | 已守 |
| 2 | 建立 ID 後暱稱沒跟著變 | `tests/server/login.test.ts`、`tests/unit/platform/records.test.ts`、`tests/unit/platform/web.test.ts` | 建 ID／換 ID 後暱稱同步 | 已守 |
| 3 | 輸入名字被鍵盤擋住 | `tests/unit/play/keyboard.test.ts`、`tests/unit/play/screen-wiring.test.ts` | 打字可見區計算 | 已守（真 iPhone 鍵盤另見手動清單） |
| 4 | 新手教學文字擋畫面 | `tests/unit/play/coach.test.ts` | 每關找空位、667×325／852×393 | 已守 |
| 5 | 一鍵加入主畫面 | `tests/unit/play/install.test.ts` | 各瀏覽器教法 | 已守（真 iPhone 另見手動清單） |
| 6 | 主畫面圖示 | `tests/unit/play/install.test.ts`、`tests/unit/play/home-icons.test.ts` | manifest／圖示檔存在 | 已守 |
| 7 | 換造型外面裡面不一致 | `tests/unit/look.test.ts`、`tests/e2e/old-look.spec.ts`、`tests/unit/play/director.test.ts` | 舊存檔、邀請連結進房同造型 | 已守 |
| 8 | 表情氣泡和名字撞 | `tests/unit/play/tags.test.ts`、`tests/unit/play/overlay-wiring.test.ts` | 名牌與泡泡不重疊 | 已守 |
| 9 | 表情沒有講話聲 | `tests/unit/audio/emote.test.ts`、`tests/unit/play/director.test.ts`、`tests/unit/emote-voice.test.ts` | 八角色喊話出聲、語氣切片、連喊壓音量、警告讓開 | 已守（測試版人聲 70 分先用，換正式版時同步更新） |
| 10 | 不同角色不同聲音 | `tests/unit/audio/emote.test.ts`、`tests/unit/play/director.test.ts`、`tests/unit/emote-voice.test.ts` | 八角色各一條音軌、編號與畫面角色一致 | 已守（測試版人聲 70 分先用，換正式版時同步更新） |
| 11 | 背景音樂成熟、預設開 | `tests/unit/audio/music.test.ts`、`tests/unit/audio/scenes.test.ts`、`tests/e2e/music.spec.ts` | 預設開、音量、場景切換 | 已守（好不好聽靠人耳） |
| 12 | 等所有人按才開始 | `tests/server/room.test.ts`、`tests/unit/party.test.ts`、`tests/server/play.test.ts` | 全員看好才開工 | 已守 |
| 13 | 客人一開始就進來沒備料時間 | `tests/unit/crew-timetable.test.ts` | 照人數與難度備料、第一批備料後才進門、批次間隔 | 已守 |
| 14 | 今日菜單步驟跑出卡片 | `tests/unit/play/menu-fit.test.ts` | 全部關卡菜單放得下 | 已守 |
| 15 | 5-6 店面太樸素 | `tests/unit/play/theme.test.ts`、`tests/unit/play/theme-release.test.ts`、`tests/unit/play/shop-thumbs.test.ts` | 店面接線、桌椅對地圖 | 已守（美感靠截圖審） |
| 16 | 小手機店名超出卡片 | `tests/unit/play/menu-fit.test.ts`、`tests/unit/play/ui.test.ts`、`tests/unit/play/screen-wiring.test.ts` | 小尺寸文字寬度 | 已守 |
| 17 | 顯示目前版本 | `tests/unit/play/notes.test.ts`、`tests/unit/play/update.test.ts`、`tests/unit/play/screen-wiring.test.ts` | 版本號與更新說明 | 已守 |
| 18 | 廚房盤子太小找不到 | `tests/unit/play/kitchen-plates.test.ts` | 盤子放大、不動客人桌盤 | 已守 |
| 19 | 自助餐中島空著不知放哪道菜 | `tests/unit/play/hints.test.ts`、`tests/unit/classic-buffet.test.ts`、`tests/unit/play/overlay-wiring.test.ts` | 提示與餐檯菜圖示 | 已守 |
| 20 | 只講菜沒講玩法（文案） | `tests/unit/play/coach.test.ts`、`tests/unit/play/hud.test.ts` | 教學文案照店型 | 已守 |
| 21 | 第一關時間不動、點餐不跑 | `tests/unit/levels.test.ts` | 開放關卡時間走、客人來 | 已守 |
| 22 | 旋轉後沒有全螢幕 | `tests/e2e/rough.spec.ts` | 直橫向切換 | 已守（只在 check:full；真 iPhone 另見手動清單） |
| 23 | 沾粉地方看不出、圖示像砧板 | `tests/unit/play/breading.test.ts`、`tests/unit/classic-buffet.test.ts` | 沾粉盆辨識、差哪步說哪步 | 已守 |
| 24 | 結算出菜數對不起來 | `tests/unit/play/result-count.test.ts` | 結帳單上下同一種數 | 已守 |
| 25 | 4-1、4-2 縮圖還是舊廚房 | `tests/unit/play/shop-thumbs.test.ts`、`tests/unit/play/director.test.ts` | 每間新店面一張自己的縮圖、不多不少；重拍工具要拍的名單和它一致（1-x、2-x 曾漏拍） | 已守 |
| 26 | 提示蓋到角色名字 | `tests/unit/play/toast.test.ts` | 操作提示位置 | 已守 |
| 27 | 四人擠名牌互疊 | `tests/unit/play/tags.test.ts` | 擠成一團分得出誰是誰 | 已守 |
| 28 | 舊頁面看不到更新提醒 | `tests/unit/play/update.test.ts`、`tests/e2e/update.spec.ts` | 舊頁面、首頁大廳提醒、玩時不吵 | 已守 |
| 29 | 選角還有舊小廚師建模 | `tests/unit/look.test.ts`、`tests/e2e/old-look.spec.ts` | 只剩八角色、舊存檔映射 | 已守 |
| 30 | 自助餐先給盤子客人自己夾 | `tests/unit/self-serve.test.ts` | 坐下只等空盤、想 3 秒不扣耐心、自己夾、廚師不能直端、自助餐六關 | 已守 |
| 31 | 手上拿什麼看不出、暫停時間同排 | `tests/unit/play/hold.test.ts`、`tests/unit/play/ui.test.ts`、`tests/e2e/step9-flow.spec.ts` | 手上大圖名字、時間暫停同排；開放 12 關（4-1～4-6、5-1～5-6）客人的泡泡與教學提示都讓開「放下」、844×390 都是橫的長圓柱；雙畫面 4-5／4-6／5-5／5-6 鏡頭上方讓位回到原標準 12px（667×325 剛好 12、其餘尺寸不超過 12，4-4 招牌 44px 例外），不夠靠右邊多留把廚房推離時間牌，工作站不被時間／暫停／分數牌蓋、門墊前緣不被食譜欄蓋；兩瀏覽器加入→開始→走路補菜→下一關→回選關→5-6 鏡頭 667×325／844×390 截圖 | 已守（未部署，真手機未試） |
| 32 | 進關閃舊店面 | `tests/unit/play/shop-load.test.ts`、`tests/unit/play/store.test.ts`、`tests/e2e/shop-load.spec.ts`、`tests/unit/play/director.test.ts` | 只見載入或新店面、重試 | 已守 |
| 33 | 沒沾粉就炸沒提示 | `tests/unit/play/breading.test.ts` | 差哪一步說哪一步 | 已守 |
| 34 | 空窯像已放生餅 | `tests/unit/play/shop-props.test.ts`、`tests/unit/play/theme-release.test.ts` | 窯底顏色辨識 | 已守（修正分支合併後複核） |
| 35 | 烤圖示是黑色平板 | `tests/unit/play/pictures.test.ts`、`tests/unit/play/breading.test.ts` | 食譜圖示對應實物 | 已守（修正分支合併後複核） |
| 36 | 可樂機看不出飲料機 | `tests/unit/play/shop-props.test.ts`、`tests/unit/play/pictures.test.ts` | 飲料機辨識 | 已守（修正分支合併後複核） |
| 37 | 斷線星門檻變低沒說明 | `tests/unit/rules.test.ts`、`tests/unit/play/eased.test.ts` | 結算說明門檻有降 | 已守 |
| 38 | 斷線角色沒半透明 | `tests/unit/play/offline-chef.test.ts` | 斷線半透明、同造型互不影響 | 已守 |
| 39 | 披薩店結算寫煮好幾鍋 | `tests/unit/play/praise.test.ts` | 結算照店型說法 | 已守 |
| 40 | 清單滑不動很卡 | `tests/unit/play/scroll.test.ts`、`tests/e2e/scroll.spec.ts` | 轉 90° 觸控滑動、橫直拿 | 已守（真 iPhone 手感另見手動清單） |
| 41 | 洗好盤子拿手上自己放 | `tests/unit/plates.test.ts`、`tests/unit/kitchen.test.ts`、`tests/e2e/plates.spec.ts` | 疊盤、分盤、放回盤架 | 已守 |
| 42 | 四人都要忙、三星有難度 | `tests/unit/human.test.ts`、`tests/unit/bots.test.ts`、`tests/unit/crew-timetable.test.ts` | 1–4 人模擬忙閒與星線 | 弱：只守備料、一批幾位和至少一星，沒有量誰在發呆；忙閒比例沒有自動測試 |
| 43 | 座位太少可以多放 | `tests/unit/play/seats.test.ts`、`tests/unit/play/crowd.test.ts`、`tests/unit/crew-timetable.test.ts` | 座位與擁擠檢查 | 已守（座位改版後複核） |
| 44 | 4-3 長桌方向錯客人離桌遠 | `tests/unit/play/theme-release.test.ts`、`tests/unit/play/seats.test.ts` | 桌方向範圍、椅距、盤在桌面；4-3、4-5 用正式模型且寬度蓋得住盤子 | 已守 |
| 45 | 自助餐數量牌疊菜上 | `tests/unit/play/counter-count.test.ts` | 四種尺寸、自助餐全關、牌子在廚房側不蓋菜、泡泡不蓋牌 | 已守 |
| 46 | 時間牌蓋工作檯 | `tests/unit/play/hold.test.ts`、`tests/unit/play/hud.test.ts` | 鏡頭讓位、時間牌不蓋站 | 已守 |
| 47 | 5-2 開場角色疊一起 | `tests/unit/levels.test.ts` | 全關卡 1–4 人出生點不重疊、不在同直排相鄰 | 已守 |
| 48 | 4-6 門墊點到食譜 | `tests/unit/play/mats.test.ts` | 門墊中心可點、雙尺寸 | 已守（修正分支合併後複核） |
| 49 | 收錢提示蓋砧板起司箱 | `tests/unit/play/hints.test.ts` | 提示避開工作站食材箱 | 已守（修正分支合併後複核） |
| 50 | 4-4 視角貼、地板紅線框 | `tests/unit/play/hold.test.ts`、`tests/unit/play/theme.test.ts`、`tests/unit/play/shop-props.test.ts`、`tests/unit/play/theme-release.test.ts` | 後牆入畫、紅框移除 | 已守（修正分支合併後複核） |
| 51 | 4-4 時間牌擋披薩招牌 | `tests/unit/play/theme.test.ts`、`tests/unit/play/hold.test.ts` | 招牌不挪不穿牆柱、鏡頭上方多留 44px、招牌露在時間牌下方 | 已守 |
| 52 | 4-6 食譜欄放不下出畫面 | `tests/unit/play/ui.test.ts`、`tests/unit/play/menu-fit.test.ts`、`tests/unit/play/screen-wiring.test.ts` | 全關卡（含 4-6 六道、5-6）667×325／852×393 食譜欄放得下不溢出 | 已守 |
| 53 | 雙畫面關沒教換區 | `tests/unit/play/coach.test.ts`、`tests/unit/play/hud.test.ts`、`tests/e2e/zone-teach.spec.ts` | 雙畫面開局教點門墊換區、單畫面不出現、提示不擋工作檯門墊 | 已守 |
| 54 | 首頁暱稱字色太淡看不清 | `tests/unit/play/home-contrast.test.ts` | 首頁暱稱對比 ≥4.5:1、667×325／844×390 首頁 e2e | 已守（muse/home-name-color 分支 1e6af4e，合併後在本分支生效） |
| 55 | 原盤子位托盤／布、盤子限放原位 | `tests/unit/plates.test.ts` | 原位改一般檯面、盤子任意放 | 已守 |
| 56 | 拿髒盤手上圖標顯示乾淨盤 | `tests/unit/play/pictures.test.ts` | 髒盤 dirty 圖與乾淨盤不同、全關卡預拍 | 已守（2026-12-27 修） |
| 57 | 5-3／5-4 太簡單（5-1／5-2 偏難可接受） | `tests/unit/star-lines-57-62.test.ts` | 5-1～5-6×1～4 人 24 列星線照核准表格（5-1 四人三星 660）、4-1～4-6 星線不變、每關總時間不動（5-3／5-4 維持 240 秒）；星線由 starTune 來源經 levels.py write 重新產生 | 已守（未部署，真手機未試） |
| 58 | 上下門口一格判定難點 | `tests/unit/play/mats.test.ts`、`tests/unit/play/screens.test.ts`、`tests/e2e/door-approach.spec.ts` | 雙畫面 7 關（4-5、4-6、5-5、5-6、1-5、1-6、3-6）兩畫面四尺寸：門墊與靠玩家側前一格中心及六成面積跨區、門墊與前一格旁邊櫃台中心及六成面積仍是櫃台、對面那格點不到、普通地板照舊、4-5 真瀏覽器點前一格來回跨區、667×325／844×390 門口截圖 | 已守（未部署，真手機未試） |
| 59 | 廚房範圍太大很空、佈局未利用 | 無 | — | 待補：佈局／建模交 Antigravity，接入後補桌椅設備對地圖測試 |
| 60 | 自助餐補菜要盤子／一次只補一個 | `tests/unit/buffet-restock-60.test.ts`、`tests/unit/classic-buffet.test.ts`、`tests/e2e/buffet-restock-60.spec.ts` | 5-1～5-6 六關每一格空手拿煮好的菜直接點餐檯補、一次加 3 份（上限 5 現有 1→4、上限 3 現有 1→3）、超過上限截斷、裝盤上也照樣補（空盤留手上）、滿了拒絕 full 菜留手上、菜不對拒絕菜留手上、今日菜單明說不用盤子一次補 3 份、5-1 真瀏覽器空手補薯條 0→3 與 667×325／844×390 截圖 | 已守（未部署，真手機未試） |
| 61 | 客人走太快 | `tests/unit/guest-walk-61.test.ts`、`tests/unit/w5-entrance.test.ts` | 客人 4 格/秒（玩家 4.2）拿掉整段 2.5 秒上限：20 格走 5 秒、開放 12 關最長路線逐關秒數（5-6 19 格 2.5→4.75 秒）、5-6 去餐檯超過 2.5 秒耐心截止往後延超過段不提早生氣不卡住、開場客人照距離走不固定 2 秒 | 已守（未部署，真手機未試） |
| 62 | 補三個變簡單需加客人平衡 | `tests/unit/star-lines-57-62.test.ts`、`tests/unit/buffet-restock-60.test.ts` | 補菜一次 3 份與新星線同版：24 列星線核對（不加客人、不改 loadAdjust／耐心／同時在場／每關時間，120 局模擬重算） | 已守（未部署，真手機未試） |
| 63 | 結算沒有下一關、回選關停舊關 | `tests/server/next-level.test.ts`、`tests/unit/levels.test.ts`、`tests/e2e/next-level.spec.ts` | 伺服器一次換關＋開始、連點／別人按／舊訊息重送只前進一關、4-6／5-6 無下一關、下一關鎖著不跳關、雙瀏覽器 4-1→4-2、667×325／844×390 結算截圖 | 已守（未部署，真手機未試） |
| 64 | 暫停時只有房主能回選關 | `tests/server/pause-quit.test.ts`、`tests/e2e/pause-quit.spec.ts` | 非房主暫停回選關全部人一起回、座位保留、不記成績、選關仍房主、等待者按不動、沒暫停非房主按不動、雙瀏覽器各按一次、667×325／844×390 暫停與確認截圖 | 已守（未部署，真手機未試） |
| 65 | 收完錢，「客人叫你收錢」還留在畫面上 | `tests/unit/play/pay-strip.test.ts` | 開放的 12 關、667×325 和 844×390：叫到自己才出現，收完就消失，換叫別人或變成誰都可以收也消失，下一位再叫到自己會再出現 | 已守（2026-12-28 修） |
| 66 | 5-6 坐著等飲料的客人，盤子還拿在身體前面 | `tests/unit/buffet-sit-plate-66.test.ts` | 自助餐 `buf.s === sit` 坐下等飲料時 `plateParts` 回傳 `undefined`（不拿胸前）、`buffetTableDishes` 將已夾盤裝菜擺上桌並與飲料並排，送完飲料正常開動與收盤、盤數守恆；5-1～5-5 拿盤／走路／坐下／吃完收盤不變 | 已守（2026-12-28 修，未部署） |
| 67 | 送到的菜先閃 0.6 秒綠勾後移出泡泡並變窄 | `tests/unit/play/order-done-flash-67.test.ts` | 三樣送一樣閃 0.6s 綠勾後消失並變窄且後項往前補、同菜兩份送一份只消一份、×N 倒數至送完才消、重連／中途加入不重閃、最後一樣不留空泡泡、其他泡泡與急不變 | 已守（2026-12-28 修） |
| 68 | 自助餐的份數牌子蓋住站在餐檯旁的人 | `tests/unit/play/counter-count.test.ts` | 宇決定不改，牌子固定在自己的菜旁邊，蓋到玩家可以接受；維持問題 45 固定廚房側守門 | 不改（宇 2026-12-28 決定） |
| 69 | 5-1 第三位客人的泡泡被推太遠，像是隔壁的 | `tests/unit/play/bubble-owner-69.test.ts`、`tests/unit/play/bubbles.test.ts` | 全 30 關全部客人座位雙尺寸（667×325、844×390）驗證泡泡邊緣到自己頭／下巴距離 <= 24px × 介面倍率 u，不蓋 HUD 與別的客人臉；備用結帳泡泡（spare）同樣短尾巴、不退回訂單泡泡、與訂單泡泡重疊 < 較小那顆 60%（2026-12-28 合入量測實際最大 52.5%，門檻由 85% 收緊） | 已守（2026-12-28 短尾巴重做＋spare 修正，未部署，真手機未試） |
| 70 | 自助餐客人多的時候，拿到餐走回座位超快 | `tests/unit/guest-walk-70.test.ts` | 5-1～5-6 的 1P 與 4P 全程逐 tick 驗證去餐檯／換餐檯／回座位三段均速 ≤ 4.4、單 tick ≤ 5、無瞬移、多人同檯擁擠；含生氣離開讓格、斷線重連一致、舊快照無 at/c0 向下相容 | 已守（2026-12-28 修，未部署，真手機未試） |
| 71 | 667×325 三枚跨區提示膠囊貼到右上計時卡 | `tests/unit/play/hints.test.ts` | 667×325 三枚膠囊（5-6 實拍寬度）＋「客人叫你收錢」提示同時出現：不蓋計時卡／分數卡／收錢提示、最右一枚離計時卡至少 4px；844×390 同樣不蓋計時卡。修前蓋計時卡 131.6px² 失敗、修後通過 | 已守（2026-12-28 修，未部署，真手機未試） |
| 72 | 1-x／2-x 菜單太少與外帶紙盒／防油紙／鐵盤太小（問題 72 補充） | `tests/unit/play/container-scale.test.ts`、`tests/unit/play/kitchen-plates.test.ts` | 全 30 關檢查手拿與檯面 `bag`、`box`、`pan` 寬度 ≥ 同場合盤子 0.9 倍、食材不飛出紙盒與單格檯面、客人桌不超出桌面 | 已守（已合併 mac/browser-test，等上線，真手機未試） |
| 73 | 湯類與滷肉飯改碗、碗維持盤子 0.75～0.85 倍且要洗 | `tests/unit/play/container-scale.test.ts`、`tests/unit/redesign-basic.test.ts` | 全關卡檢查手拿與檯面 `bowl` 寬度為同場合盤子 0.75～0.85 倍、1-1/1-2/要洗關卡碗數守恆 | 已守（已合併 mac/browser-test，等上線，真手機未試） |
| 74 | 出餐後用碗裝的菜被還成盤子，無水槽關卡最後拿不到碗 | `tests/unit/redesign-basic.test.ts` | 1-1、1-2 連續出 20 碗餛飩湯驗證碗總數守恆且盤數不增加；要洗關卡驗證碗出餐後經 `returningBowls` → `toSink(1, 1)` 進 `dirtyBowls` 並正確 save/load | 已守（已合併 mac/browser-test，等上線） |
| 75 | 雙畫面關換區提示擋住時鐘、候位客人、泡泡、工作站與玩家 | `tests/unit/play/coach.test.ts`、`tests/unit/play/hud.test.ts` | 10 個雙畫面關 × 852×393／844×390／667×325 獨立用 `local`／`world` 嚴驗時間分數按鈕、客人、泡泡、出生點與 1～3 顆邊緣提示為 0；`1-4`～`1-6`、`2-5`、`2-6` 零例外 | 已守（已合併 mac/browser-test，等上線，真手機未試） |
| 76 | 1-4～1-6 某一區、某一層非常卡（盤子擺位每格畫面重算） | `tests/unit/play/plates-cache.test.ts` | 整桌點菜關重複排場景不再重算盤位 | 已守（真 iPhone 未量） |
| 77 | 1-2、1-6、2-3、2-4 的牆擋住地板、角色和工作檯 | `tests/unit/play/shop-walls.test.ts` | 12 關每個可站格、工作檯、椅子打視線，667×325／844×390（問題 100 起牆高直接來自模型） | 已守 |
| 78 | 2-3、2-4 角色走路穿過隔牆 | `tests/unit/play/shop-walls.test.ts` | 12 關相鄰可站格之間沒有東西（樓梯除外） | 已守 |
| 79 | 畫面很多地方點了沒反應；點椅子後面的地板變成點椅子 | `tests/unit/play/taps.test.ts`、`tests/unit/play/director.test.ts` | 每個開放關卡每一區全畫面點擊、每個可站格與工作檯，667×325／844×390 | 已守（真 iPhone 未試） |
| 80 | 前角木柱、2-4 店外深灰空地、金幣牌蓋住隔壁區爐台 |  | 無 | 待補：外觀問題，等宇和 Claude 決定要不要改模型或版面，改了再補測試 |
| 81 | 備料箱、補貨檯、飲料機、食材箱看不出裡面是什麼 | `tests/unit/play/fixtures.test.ts` | 每種補貨有自己的箱子且手上／補貨檯／冷藏櫃同一模型；三種飲料機與小圖都不同；把店面組出來確認每格擺的就是新模型、背對走道的機器仍正面朝鏡頭、已有冰淇淋機的店不疊第二台；面數上限與沒有翻面。好不好認只能看畫面 | 已守（未合併、未部署，真手機未試） |
| 82 | 補貨泡泡和份數牌只有顏色圓點 | `tests/unit/play/restock-tags.test.ts` | 兩種尺寸畫 1-2～1-6：每個份數牌都畫出自己那一樣的小圖、牌子整個在畫面內、份數牌彼此不碰、小圖不壓數字；小黃瓜小圖大部分是綠的；皮蛋豆腐看得到皮蛋。小圖好不好認只能看畫面 | 已守（未合併、未部署，真手機未試） |
| 83 | 新玩法沒有教學 | `tests/unit/play/lessons.test.ts`、`tests/unit/play/coach.test.ts`、`tests/unit/play/director.test.ts`、`tests/e2e/takeaway-tap.spec.ts` | 每項教在第一次出現的關卡；機器人實際玩一局每步都出現、事件算學會；提示框不蓋東西 | 已守（真 iPhone 未試） |
| 84 | 看得到卻點不到（另一區、樓梯） | `tests/unit/play/cross-zone.test.ts`、`tests/unit/play/stairs.test.ts`、`tests/e2e/cross-zone.spec.ts`、`tests/e2e/stairs-tap.spec.ts`、`tests/unit/play/coach-button.test.ts` | 每個雙畫面關露出的另一區地板逐格走到；模型樓梯畫到的地方每 4 像素點一下都有反應、九成以上上下樓；工作檯和地板不被搶走；瀏覽器真的點 | 已守（真 iPhone 未試） |
| 85 | 帶位不用走路，上下樓、兩區不合理 | `tests/unit/escort.test.ts`、`tests/server/seating-1-4.test.ts`、`tests/unit/net/escort-weak.test.ts`、`tests/unit/play/seat-prompt-tags.test.ts`、`tests/unit/play/director.test.ts` | 入座提示不蓋隊友名牌、遠了拒絕、走到才跟、一人一組、搶同一組或同一桌、取消／斷線／離開放回、耐心用完、名額保留、上下樓與兩區、辦桌、1-4～1-6 每張桌子、存檔與重連一致、差／很差網路下兩支手機一致 | 已守（未合併、未部署，真手機未試） |
| 86 | 外帶客人被擋住、離出餐口很遠，點客人走到別的地方 | `tests/unit/play/takeaway.test.ts`、`tests/e2e/takeaway-tap.spec.ts` | 2-1～2-6 排隊第一位在出餐口前；整局模擬每格都往前補滿（拿掉會失敗）；走到一半往前補的客人不瞬移（`guests.test.ts`）；兩種尺寸點客人的頭和身體走到出餐口或椅子；出餐口提示；兩種尺寸站位和座位全滿時沒有泡泡蓋到客人、窗口、牌子（拿掉不可蓋區域會失敗）。客人實際看不看得清楚只能看畫面；2-1～2-6 兩種尺寸五個站位的身體和泡泡都走到出餐口、站在機器前面的客人算客人、機器正中間仍點得到機器、等結帳的客人點得到；瀏覽器實點 2-1、2-3、2-5、2-6 排隊前三位並往前移後交到自己的單（每一項拿掉都有測試失敗） | 已守（真 iPhone 未試） |
| 87 | 店面擋住外面的客人（1-1、1-2） | `tests/unit/play/guest-view.test.ts` | 用遊戲組出來的店面，兩種尺寸從鏡頭往每個站位的頭和上半身打視線：不被模型擋、在畫面內、在食譜欄上面、不被牌子蓋住；2-1～2-6 外帶站位也一起量（問題 86）；還擋著的 4-4 站位 4 明列在測試裡 | 已守（真手機未試；檯面上的機器和食材不在視線計算裡，靠截圖看） |
| 88 | 2-1 鏡頭取景很怪（牆往外倒、客人那排很擠） | `tests/unit/play/view.test.ts` | 兩種尺寸：2-1 俯角比原本高、廚房邊緣直立線的傾斜少三成以上、格寬少不到 5%；同時點餐時泡泡不蓋住客人的臉和上半身；只有 2-1 換鏡頭；逐格點擊沿用同檔既有測試 | 已守（真手機未試） |
| 89 | 2-3 機車在路邊等，看不出要送什麼 | `tests/unit/play/order-bubbles-89.test.ts`、`tests/e2e/takeaway-tap.spec.ts` | 每個已開放的關、每一種點單位置（座位、外帶站位、路邊停靠格）兩種尺寸都有畫得出來、不藏在分數或食譜欄後面的泡泡；2-3 兩台機車的泡泡不蓋車和別顆泡泡、尾巴短；點泡泡走到那一格；教學字寫出要什麼；瀏覽器實點兩台的泡泡和車並交餐（拿掉停靠格的泡泡位置會失敗） | 已守（真手機未試） |
| 90 | 補貨箱上的泡泡佔到走道 | `tests/unit/play/restock-tags.test.ts` | 問題 98 起補貨箱上不掛泡泡：兩種尺寸畫 1-2～1-6，補貨箱上沒有小圖、沒有牌子 | 已守（已合併、未部署，真手機未試） |
| 91 | 客人的點餐泡泡蓋住客人 | `tests/unit/play/table-bubbles-91.test.ts` | 兩種尺寸、整桌合點每一關每一區：一次一桌不蓋到任何坐著的客人；全部坐滿每桌都有泡泡、蓋到人的一定半透明；不避開客人時真的會蓋到（測試抓得到） | 已守（半透明好不好認只能看畫面） |
| 92 | 空桌標座位數字 | `tests/unit/play/seat-prompt-tags.test.ts` | 每個帶位關的每一區畫空桌，沒有任何只有數字的字 | 已守 |
| 93 | 外帶窗口切牆切出半個門窗 | `tests/unit/play/guest-view.test.ts`、`tests/unit/play/takeaway.test.ts`、`tests/e2e/takeaway-tap.spec.ts` | 窗做在模型裡，載入時不再切（看問題 100 那一列）；每個站位仍看得到客人；瀏覽器實點交餐 | 已守（好不好看、門是否完整只能看畫面） |
| 94 | 四個人擠在一起喊話，泡泡蓋到隊友名字（1-5、1-6、2-5） | `tests/unit/play/overlay-wiring.test.ts` | 每個開放關卡、兩種尺寸，喊話不蓋名牌；這三關記目前蓋掉的上限，不能更糟 | 未修（[問題 94](ISSUES.md#問題-94)）；測試只擋惡化 |
| 95 | 2-5 開局「攤位」牌子蓋住隊友名字 | 無 | — | 待補：未修（[問題 95](ISSUES.md#問題-95)），修的時候加「名牌和場內牌子不重疊」的測試 |
| 96 | 要帶位的 1-4、1-5、1-6 看不到門口，客人不是走進來的 | `tests/unit/play/host-door-96.test.ts` | 三關店面都在客人入口那一格畫門（靠鏡頭那排開在前緣矮牆上）；剛到的客人從店外經門口一格一格走到候位區，早就在等的不重走；前緣只在門口斷開，門柱矮、顏色跟著各店 | 有測試 |
| 97 | 1-2 左邊瓦斯爐旁的窗框和牆面錯開，窗戶看起來破圖 | `tests/unit/play/shop-walls.test.ts` | 用遊戲組出來的 1-2 店面：左牆的窗玻璃前後兩側都打得到牆（舊模型會失敗）。框條有沒有錯開只能看畫面 | 已守（已合併、未部署，真手機未試） |
| 98 | 補貨提示改用框框，不要泡泡 | `tests/unit/play/restock-tags.test.ts`、`tests/unit/play/lessons.test.ts` | 兩種尺寸畫 1-2～1-6：庫存足時什麼都不框、快賣完只框那一樣的箱子、沒有泡泡；任何剩量搬一箱後都不再框；1-2 教學開頭不框箱子 | 已守（已合併、未部署，真手機未試） |
| 99 | 第一次打開連結空白很久，看不到進度 | `tests/e2e/first-load.spec.ts` | 有 | 已驗證：換回舊的 `play.html` 6 項全失敗 |
| 100 | 外帶窗開太大；2-4 看得到的地板不能走 | `tests/unit/play/guest-view.test.ts`、`tests/unit/play/guests.test.ts`、`tests/unit/levels.test.ts` | 窗寬 2～3.1 格，窗台、窗頂、兩邊都有牆；站位搬動後客人走路時間和以前一樣；2-4 不能走的格子都擺了東西；走到一半換站位的客人從原地接著走 | 已守（已併入、未部署，真手機未試；好不好看只能看畫面） |
| 101 | 老店的餛飩湯和乾麵分不出來 | `tests/unit/play/noodle-bowl.test.ts` | 盤裝的麵畫在盤子上、沒有湯色、鋪得寬不成塔；食譜寫什麼容器就畫什麼；碗和盤空的、疊著、髒的高寬比和邊色都不同；有碗也有盤的關卡容器算盤子。好不好分只能看畫面 | 已驗證：換回舊的畫法 4 項失敗（未部署，真手機未試） |
| 102 | 上下地圖開口只有一格難按，中島前面被座位擋住 | `tests/unit/wide-openings-102.test.ts`、`tests/unit/play/mats.test.ts` | 有 | 已驗證：換回舊的 4-5、4-6、5-5 地圖，新測試 5 項失敗 |
| 103 | 1、2 章有些關放東西的檯面不夠 | `tests/unit/counters-103.test.ts` | 6 關的空檯面數量不能少於同意的數字，新格子都站得到；2-5 新檯面離換區門口至少 3 格。模型有沒有畫出檯面由 `check_counters.py` 和畫面確認 | 有（0.1.6.7 已上線，等宇確認；真手機未試） |
| 104 | 2-5 學生要什麼到了才知道，沒辦法先備餐 | `tests/unit/bell-preorder.test.ts`、`tests/server/bell-2-5.test.ts`、`tests/e2e/preorder.spec.ts`、`tests/unit/play/bell-ui.test.ts` | 1～4 人兩波都在走進來前 40 秒才公布（之前快照和存檔都沒有）、內容和實際來的學生一樣；公布後存檔讀回來不變、舊存檔補抽；兩人和重連看到同一份；還差幾份扣掉備餐、攤位、手上的；教學順序；兩種尺寸瀏覽器裡公布前看不到、公布後看得到預訂單且沒超出版面留的框、那個框不蓋工作格、按鈕和邊緣提示。字看不看得清楚只能看畫面 | 有（0.1.6.7 已上線，等宇確認；真手機未試） |
| 105 | 困難的關卡想做長一點 | `tests/unit/long-levels-105.test.ts`、`tests/unit/levels.test.ts` | 10 個第 5、6 關的長度 300／330 秒、第 6 關 165 秒換菜單、240 秒以後還有人潮或團客、事件不超出局長、1～4 人星線都不低於加長前。會不會太累只能真人玩 | 有（0.1.6.7 已上線，等宇確認；真手機未試） |
| 106 | 爐子被高牆、抽油煙機擋住 | `tests/unit/play/shop-sights-106-110.test.ts` | 1-4、1-5、5-4 從鏡頭看每口爐的爐面（667、844） | 已驗證：換回舊店面 3 項失敗 |
| 107 | 2-5 攤位看不出是攤位 | `tests/unit/play/shop-sights-106-110.test.ts` | 攤位下面有車身、菜架前半沒東西蓋著、分隔格有矮牆；好不好看只能看畫面 | 已驗證：換回舊店面失敗 |
| 108 | 看起來是地板卻走不到 | `tests/unit/play/guest-view.test.ts` | 每間店面模型：旁邊走得到、中間沒牆、上面沒東西的格子，地圖上都走得到；不能開的格子逐一列名和原因 | 已驗證：換回舊地圖失敗（0.1.6.7 已上線，等宇確認；真手機未試） |
| 109 | 飲料機朝鏡頭、不是朝拿的人 | `tests/unit/play/fixtures.test.ts` | 第 1、2 章飲料機的正面朝拿的人那一側 | 已守（已併入、未部署，真手機未試） |
| 110 | 2-3 機車上沒有人 | `tests/unit/play/shop-sights-106-110.test.ts`、`tests/unit/play/order-bubbles-89.test.ts` | 每台車上有比車高的人；點騎士走到那一格 | 已守（已併入、未部署，真手機未試） |
| 111 | 帶 6 人組只看到 3 個人跟著，擠在一起 | `tests/unit/follow-party-111.test.ts` | 1-4～1-6 帶 4、6 人走到桌邊，每個 tick 檢查彼此間距和踩到的格子；剛起步、轉直角、走回頭路；候位站位數 | 已驗證：換回舊程式 14 項失敗（0.1.6.7 已上線，等宇確認；真手機未試） |

## 情境覆蓋總覽

| 情境 | 守門測試 |
|---|---|
| 舊存檔 | `tests/e2e/old-look.spec.ts`、`tests/unit/platform/records.test.ts` |
| 舊網址／邀請連結 | `tests/unit/platform/invite.test.ts`、`tests/e2e/old-look.spec.ts` |
| 已開啟的舊頁面 | `tests/unit/play/update.test.ts`、`tests/e2e/update.spec.ts` |
| 直向／橫向 | `tests/e2e/rough.spec.ts`、`tests/e2e/scroll.spec.ts`、`tests/unit/play/screens.test.ts` |
| 667×325、844×390 | `tests/unit/play/taps.test.ts`（每個開放關卡）、`tests/unit/play/overlay-wiring.test.ts`、`tests/unit/play/coach.test.ts`、`tests/unit/play/hints.test.ts`、`tests/unit/play/mats.test.ts`、`tests/unit/regression.test.ts` |
| 1–4 人 | `tests/unit/bots.test.ts`（每一關）、`tests/unit/human.test.ts`、`tests/unit/levels.test.ts`、`tests/server/full-level.test.ts` |
| 弱網路 | `tests/unit/net/weak.test.ts`、`tests/unit/net/weak-gaps.test.ts`、`tests/server/weak-network.test.ts` |
| 斷線重連 | `tests/unit/mash.test.ts`（每一關、四人、玩的中途反覆存檔再載入）、`tests/unit/net/connection.test.ts`、`tests/unit/net/session.test.ts`、`tests/server/weak-network.test.ts` |
| 首頁兩尺寸（問題 54） | `tests/e2e/home.spec.ts`（667×325、844×390、852×393，check:full） |
| 每個開放關卡 | `tests/unit/bots.test.ts`、`tests/unit/play/taps.test.ts`、`tests/unit/mash.test.ts`、`tests/unit/play/overlay-wiring.test.ts`（和 `tests/unit/play/tags.test.ts` 分工）、`tests/unit/levels.test.ts`、`tests/unit/regression.test.ts`（開放名單自動納入） |

## 真 iPhone 手動檢查清單（1 分鐘）

部署後、請宇試玩前，照順序點一遍，全部正常才算過：

1. 直拿開遊戲，轉橫向：畫面滿版、沒有黑邊卡住（約 10 秒）。
2. 輸入名字：鍵盤跳出時看得到輸入框和確認鈕（約 10 秒）。
3. 加入主畫面：照畫面教法加一次，圖示正常、點開進得去（約 15 秒）。
4. 開一關滑清單：選關／菜單清單手指滑得動、不卡（約 10 秒）。
5. 音樂音效：預設都開、聽得到、不蓋過通話（約 15 秒）。
