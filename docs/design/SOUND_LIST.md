# 音效盤點清單（W15）

> 基準分支：`mac/browser-test`（行號依 2026-12-25 `aae4abd` 更新）；介面改版對照：`claude/tender-lamport-1txivh`（PR #15）。
> 範圍：`src/client/audio/`（W17a＋W17b 後 `SFX_NAMES` 共 **52** 個音效、5 條持續環境雜訊＋切菜連拍、11 首背景音樂檔）與 `src/shared/sim/types.ts` 的 `EventMap`＋介面／經典關卡設備。
> **和原作對照這一半還沒完成**：本環境無法播放 YouTube 音訊串流，除 `REQUIREMENTS.md` 記錄的推門／講話外，其餘皆標示「查不到」，不推測、不下載原作音檔。

## 1. 已經確認的關鍵線索

- `bread`（沾粉）、`stock`（自助餐補菜）、`pick`（客人夾菜）、`drink`（飲料機）、`iceCream`（冰淇淋櫃）已在 W17a 補齊並經 `gate.ts` 去重（`src/client/audio/gate.ts:26-38`）。
- **W17b 已完成接線**：
  - 從檯面拿起可樂／冰淇淋不會再誤播機器聲（`src/client/audio/sfx.ts:313-320` 檢查 `stationKind === 'dispenser'`）。
  - 包披薩盒改為 `pizzaBox`（`src/client/audio/sfx.ts:50-56,322-325`），`src/client/play/scene/director.ts:408-411` 傳入 `container: play.level.container`。
  - 披薩烤爐、炸鍋、平底鍋已拆成 `cookOven`/`cookedOven`/`ambience.oven`、`cookFryer`/`cookedFryer`/`ambience.fryer`、`cook`/`cooked`/`ambience.pan`（`src/client/audio/sfx.ts:57-74,140-150`、`src/client/audio/index.ts:212-216,229-232`、`src/client/play/scene/director.ts:537-539`）。
  - 客人快離開（`impatient`，每位只提醒一次，避開 `warn`）、客人付完錢走出門的輕微關門聲（`leave`）、自己的走路腳步聲（`step`，左右腳微幅變調、不播隊友）已由 `src/client/audio/cues.ts`（`KitchenCueTracker`）接到 `src/client/play/scene/director.ts:548-559`。
  - `join`、`gone`、`ready` 已由 `src/client/audio/cues.ts`（`RoomAudioTracker`）接到 `src/client/play/store.ts:176-178`（剛進房與重連不補播）。
  - 兩個已掃描確認授權的音效 skill（`audio-design`、`plinkfx`）已補進 `.claude/skills/README.md`。
- `go`（開工）在 `src/client/play/ui/intro.tsx` 的 `Count` 接上。`count`（倒數）從 0.1.3 起沒有地方用到，聲音先留著。
- 客人坐下同一刻就會發 `order`，所以「入座」不另加音效，以免疊在一起。
- 整桌客人預告（`party`）沒有獨立音效，`sfxFor` 讓它和半場換菜共用 `half`（`src/client/audio/sfx.ts:311-312`）。

## 2. 全事件音效對照表

> 欄位說明：「觸發位置」以最新 `mac/browser-test` 為準；原作比較同前。

### 2.1 客人與動線

| 事件 | 什麼時候響 | `src/client/audio/` 有沒有 | 程式有沒有真的觸發（檔案:行號） | 靜音時靠哪個畫面提示 | 還缺什麼 | 原作比較 |
|---|---|---|---|---|---|---|
| 客人推門（`guest` → `door`） | 門打開、新客人開始走進來 | 有：`src/client/audio/sfx.ts:115-119`（`door`），經 `src/client/audio/gate.ts:76-92` 去重（0.5s 內只響一次） | 有：`src/shared/sim/game.ts:1623,1770-1780` 發 `guest`；`src/client/play/scene/director.ts:408-412` 呼叫 `audio.event` 與 `play.openDoor()` | 門會開：`src/client/play/scene/play-view.ts:416-417,558-564`；客人走進門：`play-view.ts:522-547`（`tests/unit/w5-entrance.test.ts:111-145`）；另一區邊緣提示：`director.ts:496-507` → `src/client/play/scene/overlay.ts:744-802` | 聲音待宇試聽 | 有（玩過原作的人記得：開門有提示聲，來源 `REQUIREMENTS.md` 講門的那一條；非影片聽到、無時間點） |
| 客人講話（`guest` → `chatter`） | 門聲後 0.18s 隨機播 3–6 音節，依 `guestId` 變調 | 有：`src/client/audio/sfx.ts:120,258-294`（`chatter` / `playChatter`），`src/client/audio/gate.ts:72-91` 避開警告聲 | 有：`src/client/play/scene/director.ts:408-411` 經 `gate.ts:86-91` 觸發；事件來源 `src/shared/sim/game.ts:1623,1770-1780` | 客人走進門的動畫：`src/client/play/scene/play-view.ts:543-547`；另一區邊緣提示：`director.ts:496-507` → `overlay.ts:744-802` | 聲音待宇試聽 | 有（玩過原作的人記得：客人進來會嘰嘰喳喳，來源 `REQUIREMENTS.md` 講門的那一條；非影片聽到、無時間點） |
| 出訂單（`order`） | 客人入座／到櫃檯亮出訂單（坐下同一刻發出，因此入座不另加音效） | 有：`src/client/audio/sfx.ts:121-124`（`order`） | 有：`src/shared/sim/game.ts:1701`；`src/client/play/scene/director.ts:408-411` | 客人頭上訂單泡泡（`src/client/play/model/hud.ts:247-272`）；另一區邊緣提示：`director.ts:496-507` → `overlay.ts:744-802` | 聲音待宇試聽 | 查不到 |
| 整桌客人預告（`party` → `half`） | 整桌客人快到了，提前預告 | 有：共用 `src/client/audio/sfx.ts:164-166`（`half`），由 `sfx.ts:311-312` 對應 | 有：`src/shared/sim/types.ts:252`（`EventMap.party`）、`src/shared/sim/game.ts:1583` 發事件；`src/client/play/scene/director.ts:408-411` 播 `half` | 上方提示「一桌 N 位客人快到了，先把大桌收好」（`src/client/play/model/hud.ts:392-393`）＋大桌牌子與倒數（`overlay.ts:204-217`）；另一區邊緣提示：`director.ts:496-507` → `overlay.ts:744-802` | 已補共用 `half`（與半場換菜同音，必要時可再分流），待宇試聽 | 查不到 |
| 客人快離開 | 耐心進入低點紅區（≤ 25%）時提醒一次 | 有：`src/client/audio/sfx.ts:167-173`（`impatient`，低頻雙輕敲，避開 `warn`） | 有：`src/client/audio/cues.ts:24,163-175`（`IMPATIENT_RATIO` 與 cue）→ `src/client/play/scene/director.ts:548-559`（重連／首幀不補播） | 泡泡耐心圓餅變紅（`src/client/play/model/hud.ts:228` `moodOf`） | 已補（W17b），待宇試聽 | 查不到 |
| 客人付完錢自己走出門 | 結帳完成後客人離開座位走到門口 | 有：`src/client/audio/sfx.ts:179-182`（`leave` 輕微關門聲，ENTRANCE.md §4） | 有：`src/client/audio/cues.ts:179-217`（`cues.ts:209` 發出）→ `src/client/play/scene/director.ts:548-559`（不與 `miss`／伺服器 `leave` 重複，重連不補播） | 客人走回門口動畫：`src/client/play/scene/play-view.ts:543-547` | 已補（W17b），待宇試聽 | 查不到 |
| 客人離開扣分（`miss`） | 客人等不到而離開並扣分 | 有：`src/client/audio/sfx.ts:175-178`（`miss`） | 有：`src/shared/sim/game.ts:1511`；`src/client/play/scene/director.ts:408-411` | 紅字飄字 `−N`（`src/client/play/model/hud.ts:418-420` → `director.ts:415-419`） | 無（`miss` 與 `burnt` 是不同 SFX，待宇試聽） | 查不到 |
| 隊友斷線客人離開（`leave`） | 隊友斷線，多出客人不扣分離開 | 有：`src/client/audio/sfx.ts:179-182`（`leave`） | 有：`src/shared/sim/game.ts:1411`；`src/client/play/scene/director.ts:408-411` | 客人離開畫面 | 無（待宇試聽） | 查不到 |

### 2.2 角色操作與廚房流程

| 事件 | 什麼時候響 | `src/client/audio/` 有沒有 | 程式有沒有真的觸發（檔案:行號） | 靜音時靠哪個畫面提示 | 還缺什麼 | 原作比較 |
|---|---|---|---|---|---|---|
| 點擊（場內操作／走路） | 在廚房畫面點格子或設備 | 沒有獨立場內點擊音（僅選單有 `tap`：`src/client/audio/sfx.ts:199`） | 沒有（場內點擊未呼叫 `audio.ui`） | 目標位置標記與角色移動（`src/client/play/scene/play-view.ts:555-557`） | 視試聽需求決定是否加極輕點擊回饋 | 查不到 |
| 走路 | 角色移動時（只播自己的） | 有：`src/client/audio/sfx.ts:174,297-301`（`step`／`playStep`，左右腳音高微幅交替，隊友音量 0×） | 有：`src/client/audio/cues.ts:225-234` → `src/client/play/scene/director.ts:556-558` | 角色走路動畫 | 已補（W17b），待宇試聽 | 查不到 |
| 拿（`take`） | 拿起食材、器具、飲料或冰淇淋 | 有：`src/client/audio/sfx.ts:16-19`（`take`，隊友 0.3×）；飲料機／冰淇淋櫃另分流 `drink`/`iceCream`（`sfx.ts:313-320`） | 有：`src/shared/sim/game.ts:487,742,817`；`src/client/play/scene/director.ts:408-411` | 手上拿著物件 | 無（飲料機、冰淇淋櫃已在 W17a 分流） | 查不到 |
| 放（`put`） | 放下物品到檯面／桌面 | 有：`src/client/audio/sfx.ts:20-23`（`put`，隊友 0.3×） | 有：`src/shared/sim/game.ts:487,496,790,1849`；`src/client/play/scene/director.ts:408-411` | 物品出現在檯面 | 無（待宇試聽） | 查不到 |
| 切（進行中，持續） | 有人正在切菜 | 有：`src/client/audio/index.ts:221-225` 重複觸發 `chop`（`src/client/audio/sfx.ts:24-27`） | 有：`src/client/play/scene/director.ts:542,546` | 切菜動作與進度條 | 無（待宇試聽） | 查不到 |
| 切好（`cut`） | 一份食材切完 | 有：`src/client/audio/sfx.ts:28-31`（`cut`，隊友 0.3×） | 有：`src/shared/sim/game.ts:1214`；`src/client/play/scene/director.ts:408-414` | 角色跳一下（`director.ts:413-414`）、食材變切好外觀 | 無（待宇試聽） | 查不到 |
| 沾粉（`bread`） | 雞腿／蝦子沾粉完成 | 有：`src/client/audio/sfx.ts:32-37`（`bread`），`gate.ts:27` 去重，`sfxFor` default `sfx.ts:340-341` | 有：`src/shared/sim/game.ts:490`；`src/client/play/scene/director.ts:408-411` | 食材變沾粉外觀 | 已補（W17a），待宇試聽 | 查不到 |
| 開始煮（`cook`／`cookOven`／`cookFryer`） | 食材進鍋／烤爐／炸鍋 | 有：`src/client/audio/sfx.ts:140-150,327-334`（隊友 0.3×） | 有：`src/shared/sim/game.ts:508`；`src/client/play/scene/director.ts:408-411` 傳 `stationItem` 分流 | 設備開始烹煮進度條 | 已補（W17b），待宇試聽 | 查不到 |
| 煮（進行中，持續） | 有東西正在烹煮 | 有：`src/client/audio/index.ts:212-216,229-232`（`sizzle`／`oven`／`fryer`／`water`／`flame` 濾波雜訊） | 有：`src/client/play/scene/director.ts:530-546` | 設備進度條與蒸氣／特效 | 已補（W17b），待宇試聽 | 查不到 |
| 煮好（`cooked`／`cookedOven`／`cookedFryer`） | 烹煮進度滿 | 有：`src/client/audio/sfx.ts:57-74,331-334` | 有：`src/shared/sim/game.ts:1239`；`src/client/play/scene/director.ts:408-411` 傳 `stationItem` 分流 | 綠勾／煮好狀態 | 已補（W17b），待宇試聽 | 查不到 |
| 快燒焦（`warn`） | 煮好後進入燒焦警告 | 有：`src/client/audio/sfx.ts:75-79`（`warn`），會壓低 `chatter`（`gate.ts:25,72-74`） | 有：`src/shared/sim/game.ts:1241`；`src/client/play/scene/director.ts:408-411` | 閃爍警告條；另一區邊緣提示：`director.ts:496-507` → `overlay.ts:744-802` | 已補（W17b），待宇試聽 | 查不到 |
| 燒焦（`burnt`） | 食物燒焦扣分 | 有：`src/client/audio/sfx.ts:80-83`（`burnt`） | 有：`src/shared/sim/game.ts:1270`；`src/client/play/scene/director.ts:408-411` | 焦黑外觀與紅字飄字 `−N`（`src/client/play/model/hud.ts:418-420` → `director.ts:415-419`） | 無（待宇試聽） | 查不到 |
| 著火（`fire` + 持續） | 爐子起火 | 有：`src/client/audio/sfx.ts:84-87`（`fire`）＋持續火焰音軌（`src/client/audio/index.ts:216,234`），壓低 `chatter`（`gate.ts:25,72-74`） | 有：`src/shared/sim/game.ts:1248`；`src/client/play/scene/director.ts:408-411,530-546` | 火焰特效＋上方提示「著火了！走過去滅火」（`src/client/play/model/hud.ts:388-389`）；另一區邊緣提示：`director.ts:496-507` → `overlay.ts:744-802` | 聲音待宇試聽 | 查不到 |
| 滅火（`out`） | 火焰被滅掉 | 有：`src/client/audio/sfx.ts:88-90`（`out`） | 有：`src/shared/sim/game.ts:1210`；`src/client/play/scene/director.ts:408-411` | 火焰消失 | 無（待宇試聽） | 查不到 |
| 裝盤（`plate` 無 `dish`） | 把部分食材放進容器 | 有：`src/client/audio/sfx.ts:42-46`（`plate`，隊友 0.3×） | 有：`src/client/play/scene/director.ts:408-411`（`sfx.ts:322-325` 分流；未成菜前播 `plate`） | 盤子內多出食材 | 已補（W17b），待宇試聽 | 查不到 |
| 湊成一道菜（`plate` 有 `dish` → `dish`／`pizzaBox`） | 食材剛好湊成完整一道菜 | 有：`src/client/audio/sfx.ts:47-56,322-325`（`dish`／`pizzaBox`） | 有：`src/client/play/scene/director.ts:408-411`（`container === 'box'` 且有 `dish` 時播 `pizzaBox`） | 成品外觀 | 已補（W17b），待宇試聽 | 查不到 |
| 出餐（`serve`） | 送到客人手中 | 有：`src/client/audio/sfx.ts:125-135,163,335-339`（依 `mood` 播 `serveGreen`／`serveYellow`／`serveRed`；`more > 0` 播 `tip`） | 有：`src/shared/sim/game.ts:594,804,981`；`src/client/play/scene/director.ts:408-411` | 綠字飄字 `+N`（`src/client/play/model/hud.ts:412-413` → `director.ts:415-419`）＋角色跳一下（`director.ts:413-414`） | 無（待宇試聽） | 查不到 |
| 做不到的動作（`nope`） | 不能放、拿錯、還沒好、點未解鎖關卡 | 有：`src/client/audio/sfx.ts:183-186`（`nope`，隊友靜音 0×） | 有：`src/shared/sim/game.ts:468,483,524,637,744,821`、`src/client/play/ui/lobby.tsx:56`；`src/client/play/scene/director.ts:408-411` | 提示文字（`src/client/play/model/hud.ts:364-387`） | 無（待宇試聽） | 查不到 |
| 丟垃圾（`trash`） | 把東西丟進垃圾桶 | 有：`src/client/audio/sfx.ts:91-94`（`trash`，隊友 0.3×） | 有：`src/shared/sim/game.ts:511`；`src/client/play/scene/director.ts:408-411` | 物品消失 | 無（待宇試聽） | 查不到 |
| 洗盤（進行中，持續） | 有人正在洗碗 | 有：`src/client/audio/index.ts:215,233`（`water` 濾波雜訊） | 有：`src/client/play/scene/director.ts:543,546` | 洗碗動作與進度條 | 無（待宇試聽） | 查不到 |
| 洗盤完成（`washed`） | 髒盤洗乾淨 | 有：`src/client/audio/sfx.ts:38-41`（`washed`，隊友 0.3×） | 有：`src/shared/sim/game.ts:1219`；`src/client/play/scene/director.ts:408-411` | 變乾淨白盤 | 無（待宇試聽） | 查不到 |

### 2.3 點餐、結帳與自助餐

| 事件 | 什麼時候響 | `src/client/audio/` 有沒有 | 程式有沒有真的觸發（檔案:行號） | 靜音時靠哪個畫面提示 | 還缺什麼 | 原作比較 |
|---|---|---|---|---|---|---|
| 點餐（`ask`） | 到桌邊幫客人點好餐 | 有：`src/client/audio/sfx.ts:136-139`（`ask`，隊友 0.3×） | 有：`src/shared/sim/game.ts:730`；`src/client/play/scene/director.ts:408-411` | 泡泡從「！」變成菜色 | 無（待宇試聽） | 查不到 |
| 收小費（`tip`） | 收到桌上留下來的小費 | 有：`src/client/audio/sfx.ts:163`（`tip`） | 有：`src/shared/sim/game.ts:755`；`src/client/play/scene/director.ts:408-411` | 綠字飄字 `+N`（`src/client/play/model/hud.ts:416-417` → `director.ts:415-419`） | 無（待宇試聽） | 查不到 |
| 指名（`call`） | 客人指名叫某位玩家結帳 | 有：`src/client/audio/sfx.ts:152-157`（`call` 服務鈴雙響），壓低 `chatter`（`gate.ts:25,72-74`） | 有：`src/shared/sim/game.ts:669`；`src/client/play/scene/director.ts:408-411` | 泡泡指名標記＋隊友看到提示文字（`src/client/play/model/hud.ts:398-399`）；另一區邊緣提示：`director.ts:496-507` → `overlay.ts:744-802` | 聲音待宇試聽 | 查不到 |
| 結帳收錢（`collect`） | 被指名的人收完錢 | 有：`src/client/audio/sfx.ts:158-162`（`collect`） | 有：`src/shared/sim/game.ts:629`；`src/client/play/scene/director.ts:408-411` | 綠字飄字 `+N`＋角色跳一下；遲到有提示（`src/client/play/model/hud.ts:394-397,414-415` → `director.ts:415-419`） | 無（待宇試聽） | 查不到 |
| 自助餐補菜（`stock`） | 把做好的菜補上自助餐檯 | 有：`src/client/audio/sfx.ts:105-109`（`stock`），`gate.ts:28` 去重，`sfxFor` default `sfx.ts:340-341` | 有：`src/shared/sim/game.ts:493`；`src/client/play/scene/director.ts:408-411` | 餐檯顯示存量 `stock/cap`（`src/client/play/scene/overlay.ts:371-375`）；餐檯內容物：`src/client/play/scene/play-view.ts:641-646` | 已補（W17a），待宇試聽 | 查不到 |
| 自助餐客人夾菜（`pick`） | 客人自己從餐檯夾菜 | 有：`src/client/audio/sfx.ts:110-114`（`pick`），`gate.ts:29` 去重，`sfxFor` default `sfx.ts:340-341` | 有：`src/shared/sim/game.ts:948`；`src/client/play/scene/director.ts:408-411` | 餐檯顯示存量 `stock/cap`（`src/client/play/scene/overlay.ts:371-375`）；餐檯內容物：`src/client/play/scene/play-view.ts:641-646` | 已補（W17a，需很小聲），待宇試聽 | 查不到 |

### 2.4 關卡流程、結算與選單

| 事件 | 什麼時候響 | `src/client/audio/` 有沒有 | 程式有沒有真的觸發（檔案:行號） | 靜音時靠哪個畫面提示 | 還缺什麼 | 原作比較 |
|---|---|---|---|---|---|---|
| 半場換菜（`half`） | 關卡進行到一半換菜單／開新區 | 有：`src/client/audio/sfx.ts:164-166`（`half`；`party` 預告也共用此音，`sfx.ts:311-312`） | 有：`src/shared/sim/game.ts:1168`；`src/client/play/scene/director.ts:408-411` | `src/client/play/store.ts:258-261` 跳 `level.change.text` 提示 | 無（待宇試聽） | 查不到 |
| 最後 30 秒（`rush`） | 剩餘 30 秒，音樂換成那家店的快版 | 有：`src/client/audio/sfx.ts:187-192`（`rush`）＋`src/client/audio/music.ts` | 有：`src/shared/sim/game.ts:1800`；`src/client/play/store.ts:255` 切 `rush` 場景 | 提示文字「最後 30 秒！」（`src/client/play/model/hud.ts:390-391`）＋倒數變紅 | 無（待宇試聽） | 查不到 |
| 倒數（`count`） | 0.1.3 起開局不倒數，沒用到 | 有：`src/client/audio/sfx.ts:214`（`count`） | 無 | 無 | 待宇試聽 | 查不到 |
| 開工（`go`） | 倒數結束「開工！」 | 有：`src/client/audio/sfx.ts:215-217`（`go`） | 有：`src/client/play/ui/intro.tsx:199-208` | 畫面大字「開工！」 | 待宇試聽 | 查不到 |
| 時間到（`end`） | 關卡結束 | 有：`src/client/audio/sfx.ts:193-197`（`end`） | 有：`src/shared/sim/game.ts:1819`；`src/client/play/scene/director.ts:408-411` | 跳結算畫面 | 無（待宇試聽） | 查不到 |
| 結算逐顆星星（`star`） | 結算時一顆一顆亮星 | 有：`src/client/audio/sfx.ts:218-221`（`star`） | 有：`src/client/play/ui/result.tsx:32-38`（`star` 在 `:37`） | 星星逐顆點亮動畫 | 無（待宇試聽） | 查不到 |
| 結算明細／總分 | 結算列逐行跳出與總分定格 | 沿用 `tap`／`collect`（`src/client/audio/sfx.ts:199,158-162`） | 有：`src/client/play/ui/result.tsx:32-38`（逐行 `tap` 在 `:35`、總分 `collect` 在 `:36`） | 分數明細動畫 | 可視需求決定是否獨立音效 | 查不到 |
| 新紀錄（`record`） | 破個人最佳星數／分數 | 有：`src/client/audio/sfx.ts:222-224`（`record`） | 有：`src/client/play/ui/result.tsx:41-44`（`:43`） | 新紀錄徽章 | 無（待宇試聽） | 查不到 |
| 選單按鈕（`tap`／`back`） | 點選單按鈕、切換聲音、返回（點未解鎖關卡是 `nope`） | 有：`src/client/audio/sfx.ts:199-200`（`tap`、`back`） | 有：`src/client/play/ui/lobby.tsx:56,120,142,236,308`（`c.open ? 'tap' : 'nope'`）、`src/client/play/ui/look.tsx:71`、`src/client/play/ui/parts.tsx:71`、`src/client/play/ui/sound.tsx:28` | 按鈕狀態變化 | 無（待宇試聽） | 查不到 |
| 進房（`join`） | 朋友加入房間 | 有：`src/client/audio/sfx.ts:205-209`（`join`） | 有：`src/client/audio/cues.ts:289-291` → `src/client/play/store.ts:176-178`（剛進房與重連不補播） | 大廳座位多出玩家 | 已補（W17b），待宇試聽 | 查不到 |
| 離開（`gone`） | 朋友離開房間 | 有：`src/client/audio/sfx.ts:210-213`（`gone`） | 有：`src/client/audio/cues.ts:289-291` → `src/client/play/store.ts:176-178`（剛進房與重連不補播） | 大廳座位少一位玩家 | 已補（W17b），待宇試聽 | 查不到 |
| 準備就緒（`ready`） | 玩家在大廳按準備 | 有：`src/client/audio/sfx.ts:201-204`（`ready`） | 有：`src/client/audio/cues.ts:289-291` → `src/client/play/store.ts:176-178`（剛進房與重連不補播） | 準備狀態勾勾／動作 | 已補（W17b），待宇試聽 | 查不到 |
| 喊話（表情） | 玩家送出表情 | 有：`src/client/audio/emote.ts`＋`assets/emotes-test/*.m4a`（八角色 × 六句，**測試版人聲 70 分先用、待換正式版**，[ADR-0054](../decisions/0054-emote-voices.md)） | 有：`src/client/play/scene/director.ts` 的 `onEmote` → `audio.emote(句子, 角色)` | 角色頭上的喊話泡泡 | 正式版聲音與商用授權待定（測試版先上） | 查不到 |

### 2.5 經典關卡設備

| 設備 | 什麼時候響 | `src/client/audio/` 有沒有 | 程式有沒有真的觸發（檔案:行號） | 靜音時靠哪個畫面提示 | 還缺什麼 | 原作比較 |
|---|---|---|---|---|---|---|
| 披薩烤爐 | 披薩放進烤爐、烘烤中、烤好 | 有：`cookOven`／`cookedOven`（`src/client/audio/sfx.ts:141-145,63-68`）＋`ambience.oven`（`src/client/audio/index.ts:213,231`） | 有：`src/client/play/scene/director.ts:408-411,537,546` | 烤箱進度條與綠勾 | 已補（W17b），待宇試聽 | 查不到 |
| 炸鍋 | 薯條／炸雞／炸蝦下油鍋、炸好 | 有：`cookFryer`／`cookedFryer`（`src/client/audio/sfx.ts:146-150,69-74`）＋`ambience.fryer`（`src/client/audio/index.ts:214,232`） | 有：`src/client/play/scene/director.ts:408-411,538,546` | 炸鍋進度條與綠勾 | 已補（W17b），待宇試聽 | 查不到 |
| 平底鍋 | 煎台加熱、煎好 | 有：`cook`／`cooked`（`src/client/audio/sfx.ts:140,57-62`）＋`ambience.pan`（`src/client/audio/index.ts:212,230`） | 有：`src/client/play/scene/director.ts:408-411,539,546` | 煎台進度條與綠勾 | 已與烤爐、炸鍋分開（W17b），待宇試聽 | 查不到 |
| 沾粉碗 | 點一下沾粉 | 有：`bread`（`src/client/audio/sfx.ts:32-37`，`gate.ts:27`） | 有：`src/shared/sim/game.ts:490`；`src/client/play/scene/director.ts:408-411` | 食材變沾粉外觀 | 已補（W17a），待宇試聽 | 查不到 |
| 飲料機（`dispenser`） | 點一下拿到可樂／飲料 | 有：`drink`（`src/client/audio/sfx.ts:95-99`；`sfx.ts:315-319` 限定 `stationKind === 'dispenser'`，W17a） | 有：`src/client/play/scene/director.ts:408-411`（從檯面拿可樂已修正回 `take`） | 手上出現飲料杯 | 已補（W17a／W17b 修正誤響），待宇試聽 | 查不到 |
| 冰淇淋櫃（`dispenser`） | 點一下拿到冰淇淋 | 有：`iceCream`（`src/client/audio/sfx.ts:100-104`；`sfx.ts:315-319` 限定 `stationKind === 'dispenser'`，W17a） | 有：`src/client/play/scene/director.ts:408-411`（從檯面拿冰淇淋已修正回 `take`） | 手上出現冰淇淋 | 已補（W17a／W17b 修正誤響），待宇試聽 | 查不到 |
| 包披薩盒 | 把烤好披薩裝進外帶盒 | 有：`pizzaBox`（`src/client/audio/sfx.ts:50-56,322-325`） | 有：`src/client/play/scene/director.ts:408-411`（`container === 'box'`） | 披薩進盒外觀 | 已補（W17b），待宇試聽 | 查不到 |

### 2.6 背景音樂

| 音軌 | 什麼時候響 | `src/client/audio/` 有沒有 | 程式有沒有真的觸發（檔案:行號） | 預設狀態 | 備註 |
|---|---|---|---|---|---|
| 大廳音樂（`lobby`） | 非進行中畫面 | 有：`src/client/audio/tracks.ts`、`music.ts` | 有：`src/client/play/store.ts` 的 `audio.scene('lobby')` | 預設開，45%（`src/client/audio/index.ts` 的 `DEFAULTS`）；第一次碰畫面後開始 | 符合 ADR-0025、ADR-0052 |
| 五家店主曲（檔名＝場地代號） | 倒數與進行中 | 有：同上 | 有：`audio.scene('kitchen', 場地)` | 預設開 | 進店才下載 |
| 五家店快版（`-rush`） | 最後 30 秒，對到下一拍換 | 有：同上 | 有：`rush` 事件 → `audio.scene('rush')` | 預設開 | 沒下載好就繼續播主曲 |

## 3. 待補項目優先順序

1. **已完成（待宇試聽調整）**
   - **W17a**：`bread`、`stock`、`pick`、`drink`、`iceCream` 已補齊並登記到 `ASSET_REGISTER.md`。
   - **W17b**：從檯面拿飲料／冰淇淋誤響修正、包披薩盒（`pizzaBox`）、烤爐／炸鍋／平底鍋拆分（`cookOven`、`cookFryer`、`cookedOven`、`cookedFryer` 及 `ambience.oven`／`fryer`／`pan`）、客人快離開（`impatient`）、客人付完錢走出門（`leave`）、自己的走路腳步聲（`step`）、進房／離開／準備（`join`、`gone`、`ready`）、補登 `audio-design` 與 `plinkfx` 到 `.claude/skills/README.md`。
   - **整桌客人預告（`party`）**：共用 `half` 音效（`src/client/audio/sfx.ts:311-312`），已列在 2.1；如日後要獨立音效由 Claude 決定。
2. **後續人工與選配**
   - **原作聲音核對**：需由有音訊播放環境的人實際聽過下方影片連結，確認沒有遺漏原作的關鍵聲音。
   - **音效試聽調整**：用 `mockups/sounds/` 試聽頁由宇聽過全部音效與環境聲，依回饋再微調音量或音色。
   - **場內點擊**：試聽後決定是否需要與選單 `tap` 不同的輕回饋。

## 4. 原作影片參考連結（待人工聽音核對）

來源：[REFERENCE_VIDEO.md](REFERENCE_VIDEO.md) 第 2 節（本報告未聽過這些影片音軌；除第 2.1 節註明來自 `REQUIREMENTS.md` 的兩項外，其餘皆保留「查不到」）：

- 影1：`https://www.youtube.com/watch?v=xJihjK4o4iQ`
- 影2：`https://www.youtube.com/watch?v=-xS_mcrdJhw`
- 影3：`https://www.youtube.com/watch?v=gWJPQpx8oQo`
- 補A：`https://www.youtube.com/watch?v=5yYcOmFr2jY`
- 補B：`https://www.youtube.com/watch?v=xl9ASKwuADk`
- 補C：`https://www.youtube.com/watch?v=QH7g9DW5Fr8`
