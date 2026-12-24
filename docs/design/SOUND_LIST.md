# 音效盤點清單（W15）

> 基準分支：`mac/browser-test`；介面改版對照：`claude/tender-lamport-1txivh`（PR #15）。
> 範圍：`src/client/audio/`（`SFX_NAMES` 共 **40** 個音效、3 條環境循環音軌、2 首背景音樂）與 `src/shared/sim/types.ts` 的 `EventMap`（**28** 個模擬事件）＋介面／經典關卡設備。
> **和原作對照這一半還沒完成**：本環境無法播放 YouTube 音訊串流，除 `REQUIREMENTS.md` 記錄的推門／講話外，其餘皆標示「查不到」，不推測、不下載原作音檔。

## 1. 已經確認的關鍵線索

- `bread`（沾粉）、`stock`（自助餐補菜）、`pick`（客人夾菜）三個事件存在於 `EventMap`（`src/shared/sim/types.ts:210,229,230`），但 `sfxFor()`（`src/client/audio/sfx.ts:227-242`）沒有對應分支，且 `SFX` 中沒有同名鍵 → **回傳 `null`，完全無聲**。
- `ready`、`join`、`gone` 三個介面音效已定義在 `src/client/audio/sfx.ts:129-141`，但在 `mac/browser-test` 與 PR #15 的 `src/client/play/` 中皆**沒有任何呼叫點**。
- `count`（倒數）、`go`（開工）在 `mac/browser-test` **沒有觸發**；PR #15 已在 `src/client/play/ui/intro.tsx:208` 接上。
- **客人付完錢自己走出門、走路、客人快離開**目前沒有對應事件或音效（客人坐下同一刻就會發 `order`，所以「入座」不另加音效，以免疊在一起）。
- 經典關卡的**披薩烤爐、炸鍋、平底鍋**共用同一組 `cook`／`cooked`／`ambience.cooking` 滋滋聲，沒有設備區分。

## 2. 全事件音效對照表

> 欄位說明：「觸發位置」以 `mac/browser-test` 為準，PR #15 有改動時附在同格。「原作（Ready, Set, Cook!）」因無音訊播放能力，除推門與客人講話有 `REQUIREMENTS.md` 紀錄外，其餘標示「查不到」。

### 2.1 客人與動線

| 事件 | 什麼時候響 | `src/client/audio/` 有沒有 | 程式有沒有真的觸發（檔案:行號） | 靜音時靠哪個畫面提示 | 還缺什麼 | 原作比較 |
|---|---|---|---|---|---|---|
| 客人推門（`guest` → `door`） | 門打開、新客人開始走進來 | 有：`sfx.ts:61-65`（`door`），經 `gate.ts:61-77` 去重（0.5s 內只響一次） | 有：`game.ts` 發 `guest`；`director.ts:226` 呼叫 `audio.event`（PR #15 為 `director.ts:269`） | **還沒有**（門目前是固定方塊，`scene/kitchen.ts` 的 `case 'entrance'`；`mac/browser-test` 客人直接出現在座位，走進來要等 W5 3b；另一區的邊緣提示在 `model/screens.ts` 只有計算與測試，畫面尚未接上） | 畫面缺開門動畫與另一區邊緣提示（等 W5 3b）；聲音待宇試聽 | 有（玩過原作的人記得：開門有提示聲，來源 `REQUIREMENTS.md` 講門的那一條；非影片聽到、無時間點） |
| 客人講話（`guest` → `chatter`） | 門聲後 0.18s 隨機播 3–6 音節，依 `guestId` 變調 | 有：`sfx.ts:66,186-222`（`chatter` / `playChatter`），`gate.ts:71-76` 避開警告聲 | 有：`director.ts:226`（PR #15 為 `director.ts:269`）經 `gate.ts:75` 觸發 | **還沒有**（走進門動畫要等 W5 3b） | 畫面缺進門動畫；聲音待宇試聽 | 有（玩過原作的人記得：客人進來會嘰嘰喳喳，來源 `REQUIREMENTS.md` 講門的那一條；非影片聽到、無時間點） |
| 出訂單（`order`） | 客人入座／到櫃檯亮出訂單（坐下同一刻發出，因此入座不另加音效） | 有：`sfx.ts:67-70`（`order`） | 有：`game.ts:1490`；`director.ts:226`（PR #15 為 `director.ts:269`） | 客人頭上訂單泡泡；**還沒有**另一區的邊緣提示（`model/screens.ts` 尚未接到畫面） | 畫面缺另一區邊緣提示；需確認不會被 `chatter` 蓋住 | 查不到 |
| 客人快離開 | 耐心進入危險紅區時 | 沒有 | 沒有（`EventMap` 無事件） | 泡泡耐心圓餅變紅（`model/hud.ts`） | 缺低干擾提醒音（W17b 從畫面耐心計算，避開 `warn` 快燒焦） | 查不到 |
| 客人付完錢自己走出門 | 結帳完成後客人離開餐廳 | 沒有（`leave` 只在隊友斷線時發） | 沒有 | **還沒有**（走出門動畫等 W5 3b） | 缺很輕的關門聲（ENTRANCE.md §4 規定；列 W17b） | 查不到 |
| 客人離開扣分（`miss`） | 客人等不到而離開並扣分 | 有：`sfx.ts:103-106`（`miss`） | 有：`game.ts:1447`；`director.ts:226`（PR #15 為 `director.ts:269`） | 紅字飄字 `−N`（`hud.ts:346-347` → `director.ts:229-234`） | 無（需確認與 `burnt` 區分） | 查不到 |
| 隊友斷線客人離開（`leave`） | 隊友斷線，多出客人不扣分離開 | 有：`sfx.ts:107-110`（`leave`） | 有：`game.ts:1356`；`director.ts:226`（PR #15 為 `director.ts:269`） | 客人離開畫面 | 無 | 查不到 |

### 2.2 角色操作與廚房流程

| 事件 | 什麼時候響 | `src/client/audio/` 有沒有 | 程式有沒有真的觸發（檔案:行號） | 靜音時靠哪個畫面提示 | 還缺什麼 | 原作比較 |
|---|---|---|---|---|---|---|
| 點擊（場內操作／走路） | 在廚房畫面點格子或設備 | 沒有獨立場內點擊音（僅選單有 `tap`：`sfx.ts:127`） | 沒有（場內點擊未呼叫 `audio.ui`） | 目標位置標記與角色移動（W5/PR #15 介面） | 視試聽需求決定是否加極輕點擊回饋 | 查不到 |
| 走路 | 角色移動時（只播自己的） | 沒有 | 沒有（`EventMap` 無事件） | 角色走路動畫 | 缺很輕、僅本機播放的腳步聲（W17b） | 查不到 |
| 拿（`take`） | 拿起食材、器具、飲料或冰淇淋 | 有：`sfx.ts:7-10`（`take`，隊友 0.3×） | 有：`game.ts:449,701,774`；`director.ts:226`（PR #15 為 `director.ts:269`） | 手上拿著物件 | 飲料機、冰淇淋櫃目前共用此音（W17a 處理） | 查不到 |
| 放（`put`） | 放下物品到檯面／桌面 | 有：`sfx.ts:11-14`（`put`，隊友 0.3×） | 有：`game.ts:449,458,748,1637`；`director.ts:226`（PR #15 為 `director.ts:269`） | 物品出現在檯面 | 無 | 查不到 |
| 切（進行中，持續） | 有人正在切菜 | 有：`index.ts:206-214` 重複觸發 `chop`（`sfx.ts:15-18`） | 有：`director.ts:295,299`（PR #15 為 `director.ts:359`） | 切菜動作與進度條 | 無 | 查不到 |
| 切好（`cut`） | 一份食材切完 | 有：`sfx.ts:19-22`（`cut`，隊友 0.3×） | 有：`game.ts:1159`；`director.ts:226`（PR #15 為 `director.ts:269`） | 角色跳一下（`director.ts:227-228`）、食材變切好外觀 | 無 | 查不到 |
| 沾粉（`bread`） | 雞腿／蝦子沾粉完成 | **沒有**（`sfxFor` 無分支、`SFX` 無鍵） | 有發事件但**沒播聲**：`game.ts:452` | 食材變沾粉外觀 | 缺 `bread` 音效與 `sfxFor` 對應（W17a） | 查不到 |
| 開始煮（`cook`） | 食材進鍋／烤爐／炸鍋 | 有：`sfx.ts:86`（`cook`，隊友 0.3×） | 有：`game.ts:470`；`director.ts:226`（PR #15 為 `director.ts:269`） | 設備開始烹煮進度條 | 烤爐／炸鍋／平底鍋目前共用同音（W17b 拆分） | 查不到 |
| 煮（進行中，持續） | 有東西正在烹煮 | 有：`index.ts:203,219`（`sizzle` 濾波雜訊） | 有：`director.ts:293,299`（PR #15 為 `director.ts:359`） | 設備進度條與蒸氣／特效 | 烤爐／炸鍋／平底鍋共用同一條滋滋聲（W17b 拆分） | 查不到 |
| 煮好（`cooked`） | 烹煮進度滿 | 有：`sfx.ts:35-40`（`cooked`） | 有：`game.ts:1184`；`director.ts:226`（PR #15 為 `director.ts:269`） | 綠勾／煮好狀態 | 依設備區分提示音（W17b） | 查不到 |
| 快燒焦（`warn`） | 煮好後進入燒焦警告 | 有：`sfx.ts:41-45`（`warn`），會壓低 `chatter`（`gate.ts:25,57-59`） | 有：`game.ts:1186`；`director.ts:226`（PR #15 為 `director.ts:269`） | 閃爍警告條；**還沒有**另一區邊緣提示（`model/screens.ts` 尚未接到畫面） | 畫面缺另一區邊緣提示 | 查不到 |
| 燒焦（`burnt`） | 食物燒焦扣分 | 有：`sfx.ts:46-49`（`burnt`） | 有：`game.ts:1215`；`director.ts:226`（PR #15 為 `director.ts:269`） | 焦黑外觀與紅字飄字 `−N`（`hud.ts:346-347`） | 無 | 查不到 |
| 著火（`fire` + 持續） | 爐子起火 | 有：`sfx.ts:50-53`（`fire`）＋持續火焰音軌（`index.ts:205,221`），壓低 `chatter` | 有：`game.ts:1193`；`director.ts:226,292,299`（PR #15 為 `director.ts:269,359`） | 火焰特效＋上方提示「著火了！走過去滅火」（`hud.ts:318-319`）；**還沒有**另一區邊緣提示（`model/screens.ts` 尚未接到畫面） | 畫面缺另一區邊緣提示 | 查不到 |
| 滅火（`out`） | 火焰被滅掉 | 有：`sfx.ts:54-56`（`out`） | 有：`game.ts:1155`；`director.ts:226`（PR #15 為 `director.ts:269`） | 火焰消失 | 無 | 查不到 |
| 裝盤（`plate` 無 `dish`） | 把部分食材放進容器 | 有：`sfx.ts:27-31`（`plate`，隊友 0.3×） | 有：`game.ts:465`；`director.ts:226`（PR #15 為 `director.ts:269`） | 盤子內多出食材 | 包披薩盒目前共用（W17a） | 查不到 |
| 湊成一道菜（`plate` 有 `dish` → `dish`） | 食材剛好湊成完整一道菜 | 有：`sfx.ts:32-34`（`dish`），`sfx.ts:232-233` 分流 | 有：`game.ts:465`；`director.ts:226`（PR #15 為 `director.ts:269`） | 成品外觀 | 包披薩盒目前共用（W17a） | 查不到 |
| 出餐（`serve`） | 送到客人手中 | 有：`sfx.ts:71-81,99`（依 `mood` 播 `serveGreen`／`serveYellow`／`serveRed`；`more > 0` 播 `tip`），`sfx.ts:234-238` | 有：`game.ts:554,761,934`；`director.ts:226`（PR #15 為 `director.ts:269`） | 綠字飄字 `+N`（`hud.ts:340-341`）＋角色跳一下（`director.ts:227-228`） | 無 | 查不到 |
| 做不到的動作（`nope`） | 不能放、拿錯、還沒好、點未解鎖關卡 | 有：`sfx.ts:111-114`（`nope`，隊友靜音 0×） | 有：`game.ts:430,445,486,597,703,778`、`ui/lobby.tsx:84`（點未解鎖關卡，PR #15 為 `lobby.tsx:56`）；`director.ts:226`（PR #15 為 `director.ts:269`） | 提示文字（`hud.ts:316-317`） | 無 | 查不到 |
| 丟垃圾（`trash`） | 把東西丟進垃圾桶 | 有：`sfx.ts:57-60`（`trash`，隊友 0.3×） | 有：`game.ts:473`；`director.ts:226`（PR #15 為 `director.ts:269`） | 物品消失 | 無 | 查不到 |
| 洗盤（進行中，持續） | 有人正在洗碗 | 有：`index.ts:204,220`（`water` 濾波雜訊） | 有：`director.ts:296,299`（PR #15 為 `director.ts:359`） | 洗碗動作與進度條 | 無 | 查不到 |
| 洗盤完成（`washed`） | 髒盤洗乾淨 | 有：`sfx.ts:23-26`（`washed`，隊友 0.3×） | 有：`game.ts:1164`；`director.ts:226`（PR #15 為 `director.ts:269`） | 變乾淨白盤 | 無 | 查不到 |

### 2.3 點餐、結帳與自助餐

| 事件 | 什麼時候響 | `src/client/audio/` 有沒有 | 程式有沒有真的觸發（檔案:行號） | 靜音時靠哪個畫面提示 | 還缺什麼 | 原作比較 |
|---|---|---|---|---|---|---|
| 點餐（`ask`） | 到桌邊幫客人點好餐 | 有：`sfx.ts:82-85`（`ask`，隊友 0.3×） | 有：`game.ts:690`；`director.ts:226`（PR #15 為 `director.ts:269`） | 泡泡從「！」變成菜色 | 無 | 查不到 |
| 收小費（`tip`） | 收到桌上留下來的小費 | 有：`sfx.ts:99`（`tip`） | 有：`game.ts:714`；`director.ts:226`（PR #15 為 `director.ts:269`） | 綠字飄字 `+N`（`hud.ts:344-345`） | 無 | 查不到 |
| 指名（`call`） | 客人指名叫某位玩家結帳 | 有：`sfx.ts:88-93`（`call` 服務鈴雙響），壓低 `chatter`（`gate.ts:25`） | 有：`game.ts:629`；`director.ts:226`（PR #15 為 `director.ts:269`） | 泡泡指名標記＋隊友看到提示文字（`hud.ts:326-327`）；**還沒有**另一區邊緣提示（`model/screens.ts` 尚未接到畫面） | 畫面缺另一區邊緣提示 | 查不到 |
| 結帳收錢（`collect`） | 被指名的人收完錢 | 有：`sfx.ts:94-98`（`collect`） | 有：`game.ts:589`；`director.ts:226`（PR #15 為 `director.ts:269`） | 綠字飄字 `+N`＋角色跳一下；遲到有提示（`hud.ts:322-325`） | 無 | 查不到 |
| 自助餐補菜（`stock`） | 把做好的菜補上自助餐檯 | **沒有**（`sfxFor` 無分支、`SFX` 無鍵） | 有發事件但**沒播聲**：`game.ts:455` | **還沒有**（`src/client/` 尚未讀取並顯示餐檯庫存數字） | 缺 `stock` 音效（W17a）與畫面存量顯示 | 查不到 |
| 自助餐客人夾菜（`pick`） | 客人自己從餐檯夾菜 | **沒有**（`sfxFor` 無分支、`SFX` 無鍵） | 有發事件但**沒播聲**：`game.ts:903` | **還沒有**（`src/client/` 尚未讀取並顯示餐檯庫存數字） | 缺 `pick` 音效（W17a，需很小聲）與畫面存量顯示 | 查不到 |

### 2.4 關卡流程、結算與選單

| 事件 | 什麼時候響 | `src/client/audio/` 有沒有 | 程式有沒有真的觸發（檔案:行號） | 靜音時靠哪個畫面提示 | 還缺什麼 | 原作比較 |
|---|---|---|---|---|---|---|
| 半場換菜（`half`） | 關卡進行到一半換菜單／開新區 | 有：`sfx.ts:100-102`（`half`） | 有：`game.ts:1113`；`director.ts:226`（PR #15 為 `director.ts:269`） | `store.ts:180-183` 跳 `level.change.text` 提示 | 無 | 查不到 |
| 最後 30 秒（`rush`） | 剩餘 30 秒，音樂加速 1.24× | 有：`sfx.ts:115-120`（`rush`）＋`index.ts:240,255` | 有：`game.ts:1592`；`store.ts:177` 切 `rush` 場景（PR #15 為 `store.ts:245`） | 提示文字「最後 30 秒！」（`hud.ts:320-321`）＋倒數變紅 | 無 | 查不到 |
| 倒數（`count`） | 開局 3、2、1 | 有：`sfx.ts:142`（`count`） | **`mac/browser-test`：沒有**；PR #15 有：`ui/intro.tsx:208` | 畫面大字 3、2、1 | 等 #15 合併即接通 | 查不到 |
| 開工（`go`） | 倒數結束「開工！」 | 有：`sfx.ts:143-145`（`go`） | **`mac/browser-test`：沒有**；PR #15 有：`ui/intro.tsx:208` | 畫面大字「開工！」 | 等 #15 合併即接通 | 查不到 |
| 時間到（`end`） | 關卡結束 | 有：`sfx.ts:121-125`（`end`） | 有：`game.ts:1607`；`director.ts:226`（PR #15 為 `director.ts:269`） | 跳結算畫面 | 無 | 查不到 |
| 結算逐顆星星（`star`） | 結算時一顆一顆亮星 | 有：`sfx.ts:146-149`（`star`） | 有：`ui/result.tsx:19`（PR #15 為 `ui/result.tsx:33-37`） | 星星逐顆點亮動畫 | 無 | 查不到 |
| 結算明細／總分 | 結算列逐行跳出與總分定格 | 沿用 `tap`／`collect` | `mac/browser-test`：沒有；PR #15 有：`ui/result.tsx:33-36` | 分數明細動畫 | 可視需求決定是否獨立音效 | 查不到 |
| 新紀錄（`record`） | 破個人最佳星數／分數 | 有：`sfx.ts:150-152`（`record`） | 有：`ui/result.tsx:21`（PR #15 為 `ui/result.tsx:43`） | 新紀錄徽章 | 無 | 查不到 |
| 選單按鈕（`tap`／`back`） | 點選單按鈕、切換聲音、返回（點未解鎖關卡是 `nope`） | 有：`sfx.ts:127-128`（`tap`、`back`） | 有：`ui/lobby.tsx:68,84`（`c.open ? 'tap' : 'nope'`）、`ui/look.tsx:64`、`ui/parts.tsx:65`、`ui/sound.tsx:28`（PR #15 為 `lobby.tsx:56,120,142,236,308`、`look.tsx:71`、`parts.tsx:71`、`sound.tsx:28`） | 按鈕狀態變化 | 無 | 查不到 |
| 進房（`join`） | 朋友加入房間 | 有：`sfx.ts:133-137`（`join`） | **沒有**（`mac/browser-test` 與 PR #15 都未呼叫） | 大廳座位多出玩家 | 缺觸發接線（W17b） | 查不到 |
| 離開（`gone`） | 朋友離開房間 | 有：`sfx.ts:138-141`（`gone`） | **沒有**（`mac/browser-test` 與 PR #15 都未呼叫） | 大廳座位少一位玩家 | 缺觸發接線（W17b） | 查不到 |
| 準備就緒（`ready`） | 玩家在大廳按準備 | 有：`sfx.ts:129-132`（`ready`） | **沒有**（`mac/browser-test` 與 PR #15 都未呼叫） | 準備狀態勾勾／動作 | 缺觸發接線（W17b） | 查不到 |
| 表情（`emote`） | 玩家送出表情符號 | 有：`sfx.ts:153`（`emote`） | 有：`director.ts:208`（PR #15 為 `director.ts:244`） | 角色頭上表情符號 | 無 | 查不到 |

### 2.5 經典關卡設備

| 設備 | 什麼時候響 | `src/client/audio/` 有沒有 | 程式有沒有真的觸發（檔案:行號） | 靜音時靠哪個畫面提示 | 還缺什麼 | 原作比較 |
|---|---|---|---|---|---|---|
| 披薩烤爐 | 披薩放進烤爐、烘烤中、烤好 | 只有共用 `cook`／`cooked`／`ambience.cooking`（`sfx.ts:86,35-40`、`index.ts:203`） | 走共用 `cook`（`game.ts:470`）與 `ambience.cooking`（`director.ts:293`） | 烤箱進度條與綠勾 | 缺專屬烘烤／出爐叮聲（W17b） | 查不到 |
| 炸鍋 | 薯條／炸雞／炸蝦下油鍋、炸好 | 只有共用 `cook`／`cooked`／`ambience.cooking`（同上） | 走共用 `cook`（`game.ts:470`）與 `ambience.cooking`（`director.ts:293`） | 炸鍋進度條與綠勾 | 缺專屬油炸滾泡聲／起鍋聲（W17b） | 查不到 |
| 平底鍋 | 煎台加熱、煎好 | 只有共用 `cook`／`cooked`／`ambience.cooking`（同上） | 走共用 `cook`（`game.ts:470`）與 `ambience.cooking`（`director.ts:293`） | 煎台進度條與綠勾 | 保留滋滋聲給平底鍋，與烤爐、炸鍋區分（W17b） | 查不到 |
| 沾粉碗 | 點一下沾粉 | **沒有** | `game.ts:452` 發 `bread`，但 `sfxFor` 回傳 `null` | 食材變沾粉外觀 | 缺 `bread` 音效（W17a） | 查不到 |
| 飲料機（`dispenser`） | 點一下拿到可樂／飲料 | 只有共用 `take`（`sfx.ts:7-10`） | 走 `take`（`game.ts:449`） | 手上出現飲料杯 | 缺專屬倒飲料／氣泡聲（W17a） | 查不到 |
| 冰淇淋櫃（`dispenser`） | 點一下拿到冰淇淋 | 只有共用 `take`（`sfx.ts:7-10`） | 走 `take`（`game.ts:449`） | 手上出現冰淇淋 | 缺專屬挖取／冷櫃輕音（W17a） | 查不到 |
| 包披薩盒 | 把烤好披薩裝進外帶盒 | 只有共用 `plate`／`dish`（`sfx.ts:27-34`） | 走 `plate`（`game.ts:465`） | 披薩進盒外觀 | 缺紙盒開合／輕壓聲（W17a） | 查不到 |

### 2.6 背景音樂

| 音軌 | 什麼時候響 | `src/client/audio/` 有沒有 | 程式有沒有真的觸發（檔案:行號） | 預設狀態 | 備註 |
|---|---|---|---|---|---|
| 大廳音樂（`LOBBY`） | 非進行中畫面 | 有：`song.ts`、`index.ts:253` | 有：`store.ts:65`（PR #15 為 `store.ts:98`） | 預設關閉（`index.ts:47`，`music: 0`） | 符合 ADR-0025 |
| 廚房音樂（`KITCHEN`） | 倒數與進行中；`rush` 加速 1.24× | 有：`song.ts`、`index.ts:240,253,255` | 有：`store.ts:66,177`（PR #15 為 `store.ts:99,245`） | 預設關閉 | 符合 ADR-0025 |

## 3. 待補項目優先順序

1. **高（規則已有事件，但完全無聲或沒接）**
   - **W17a**：`bread`（沾粉碗）、`stock`（自助餐補菜）、`pick`（自助餐客人夾菜，需很小聲）補音效與 `sfxFor` 對應。
   - **W17b**：`join`／`gone`／`ready` 等 #15 合併後接上觸發點。
   - `count`／`go`：PR #15 已接上（`ui/intro.tsx:208`），合併後驗證不重複播。
2. **中（玩家關鍵回饋與設備辨識度）**
   - **W17a**：飲料機／冰淇淋櫃／包披薩盒（若 `take`、`plate` 帶的資料足夠分，直接在 `sfxFor` 拆分；不夠分的留給 W17b）。
   - **W17b**：客人快離開（低干擾提醒，避開 `warn` 快燒焦）、客人付完錢自己走出門（很輕的關門聲，ENTRANCE.md §4）、披薩烤爐／炸鍋／平底鍋拆開 `cook`／`cooked` 與持續環境聲。
   - **畫面提示缺口**（非音效工作）：餐檯存量數字、`model/screens.ts` 另一區邊緣提示、門打開與客人走進／走出門動畫（W5 3b）。
3. **低（細節與手感）**
   - **W17b**：走路（極輕、僅本機播放）。
   - **場內點擊**：試聽後決定是否需要與選單 `tap` 不同的輕回饋。

## 4. 原作影片參考連結（待人工聽音核對）

來源：[REFERENCE_VIDEO.md](REFERENCE_VIDEO.md) 第 2 節（本報告未聽過這些影片音軌；除第 2.1 節註明來自 `REQUIREMENTS.md` 的兩項外，其餘皆保留「查不到」）：

- 影1：`https://www.youtube.com/watch?v=xJihjK4o4iQ`
- 影2：`https://www.youtube.com/watch?v=-xS_mcrdJhw`
- 影3：`https://www.youtube.com/watch?v=gWJPQpx8oQo`
- 補A：`https://www.youtube.com/watch?v=5yYcOmFr2jY`
- 補B：`https://www.youtube.com/watch?v=xl9ASKwuADk`
- 補C：`https://www.youtube.com/watch?v=QH7g9DW5Fr8`
