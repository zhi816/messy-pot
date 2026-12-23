# 04. 圖形鑑別對照與完整截圖庫索引

> **摘要**：本文件提供《Ready, Set, Cook!》關鍵視覺元件（HUD、操作白／綠圈回饋、耐心色階、結算版面）之圖形鑑別對照，並列出 `images/` 下全部 42 張驗證截圖與 2 支實玩 GIF 的完整檔名與用途索引。

---

## 1. 核心視覺與圖形鑑別對照表

| 視覺元件 | 原作設計特徵（實機鑑別） | 對應參考圖 |
| --- | --- | --- |
| **頂部 HUD 列** | 左上：選單／`?`／金幣（負分轉紅字）；中／右：倒數計時（最後 30 秒轉大字紅警告）＋暫停鈕 | `./images/official/unity_01_hero.png`、`./images/community/community_04_diner_gameplay_negative_score_hud.jpg` |
| **底部食譜列** | 常駐本關所有菜色的「成品 ← 食材／步驟」橫向圖示卡，新手免背食譜 | `./images/yt/yt_recipes_all_themes_strip.jpg` |
| **操作回饋符號** | 腳下白色光圈＋`YOU`；持物時可互動站亮**白圈**；選定目標轉**綠圈**＋地面白色 **`X`** | `./images/yt/yt_chopping_white_circles.jpg`、`./images/official/unity_03_gameplay_gif1_keyframe.png` |
| **加工進度條** | 切菜／洗盤／烤箱工作站上方浮現藍／白色進度條；油鍋／烤箱完成彈出**綠色打勾 `✓`** | `./images/official/ezone_05.jpg`、`./images/official/hkppl_04.jpeg`、`./images/official/unity_04_gameplay_gif2_keyframe.png` |
| **客人氣泡與耐心** | 點餐前為 `!` 氣泡；等餐為菜色圖；結帳為金幣（Buffet 附玩家名）；左側圓餅依序 **綠 → 黃 → 紅** | `./images/official/ezone_04.jpg`、`./images/qa/qa_04_sakura_named_checkout_wave.jpg` |
| **大廳與觀戰** | 頂部 `PLAY / SPECTATORS`；左側角色自訂＋4 槽（含橘色踢人靴）；右側 6 關三星與難度標籤 | `./images/official/ezone_02.jpg`、`./images/official/yt_lobby_buffet_levels_and_kick.jpg` |
| **結算畫面** | 四欄 `EARNINGS`／`LOSSES`／`TABLE TIPS`／`TOTAL SCORE`、1–3★ 門檻進度條、`NEW BEST!`、`RESTART / MAIN MENU` | `./images/yt/yt_terrace_score_breakdown.jpg`、`./images/official/ezone_06.jpg` |

---

## 2. 完整圖庫索引（42 張截圖＋2 支實玩 GIF）

### A. 官方與媒體高清圖（`./images/official/`，16 張＋2 GIF）
- `unity_01_hero.png` — 桌機版 Messenger 通話安全區＋完整 HUD
- `unity_03_gameplay_gif1.gif` / `unity_03_gameplay_gif1_keyframe.png` — 點擊 `X`、目標綠圈、洗盤藍色進度條
- `unity_04_gameplay_gif2.gif` / `unity_04_gameplay_gif2_keyframe.png` — Buffet 弧形餐檯補菜計數、負分、油鍋綠勾
- `ezone_01.png` — 手機 Messenger 遊戲入口
- `ezone_02.jpg` — 手機橫向大廳、角色自訂、選關與 `PLAY/SPECTATORS`
- `ezone_03.jpg` — 開場 `TODAY'S MENU` 菜單彈窗
- `ezone_04.jpg` — 手機橫向 Diner 實玩（綠／黃／紅三階段耐心＋套餐）
- `ezone_05.jpg` — Opening 實玩（砧板切菜藍色進度條）
- `ezone_06.jpg` — Diner 三星結算（330 分 `NEW BEST!`）
- `hkppl_01.jpeg` — 快餐 `HOW TO PLAY: FAST FOOD` 三格教學
- `hkppl_02.jpeg` — Solo／`CO-OP` 雙分頁大廳與 `+ INVITE!`
- `hkppl_03.jpeg` — 開場 `COOK!` 空場廚房總覽
- `hkppl_04.jpeg` — 寬螢幕 Diner 實玩與烤箱進度條
- `yt_lobby_italian_6levels_v116.jpg` — `v1.16.0` Italian 6 關難度標籤與橘色踢人靴
- `yt_lobby_buffet_levels_and_kick.jpg` — Buffet 大廳、難度標籤與 0 星無鎖頭直開
- `yt_buffet_waterfront_4to3_safearea.jpg` — Waterfront 固定 4:3 核心視口與左右安全留白

### B. YouTube 720p 實玩與機制逐幀擷取（`./images/yt/`，16 張）
- `yt_italian_3p_gameplay_hud.jpg` — 3P 義式披薩完整 HUD 與 `+20/+15` 跳字
- `yt_takeaway_counter_queue.jpg` — Takeaway 4 座外帶收銀櫃檯實玩
- `yt_takeaway_oven_progress_red_timer.jpg` — Takeaway 烤箱進度條與紅／綠緊急耐心對照
- `yt_cafe_sakura_named_checkout.jpg` — Cafe Sakura 同桌多人指名結帳實景
- `yt_buffet_3p_gameplay.jpg` — 3P 炸物 Buffet 實玩與多步驟炸物食譜
- `yt_lobby_level_select_spectator.jpg` — 大廳 `PLAY/SPECTATORS` 與主題分頁
- `yt_terrace_curved_counter.jpg` — Terrace 雙弧形檯面與 4 道食譜列
- `yt_terrace_score_breakdown.jpg` — Terrace 結算明細（`EARNINGS / LOSSES / TABLE TIPS / TOTAL SCORE`）
- `yt_opening_star_thresholds_20_35_50.jpg` — Opening 星級門檻 `20 / 35 / 50`
- `yt_takeaway_3star_settlement.jpg` — Takeaway 2P 結算（`1★ 75 / 2★ 150 / 200 分 3★`）
- `yt_buffet_3p_3star_settlement.jpg` — Buffet 3P 結算（`1★ 150 / 415 分 3★`）
- `yt_cafe_sakura_3star_settlement.jpg` — Cafe Sakura 2P 3★ 結算（370 分）
- `yt_chopping_white_circles.jpg` — 手持食材時可行目標自動亮白圈實證
- `yt_recipes_all_themes_strip.jpg` — 四大關卡底部食譜列完整拼圖
- `yt_named_checkout_sequence.jpg` — Cafe Sakura 指名結帳逐 2 秒完整流程
- `yt_tip_trashcan.jpg` — 官方載入卡 `TRASHCAN` 規則說明

### C. 計分與 QA 狀態機逐幀實證（`./images/qa/`，5 張）
- `qa_01_diner_pizza_20_popup.jpg` — Diner 3P 披薩上菜 `+20` 跳字
- `qa_02_diner_checkout_tip_15.jpg` — Diner 3P 綠圈桌邊結帳 `+15` 小費與留髒盤
- `qa_03_buffet_3p_score_breakdown.jpg` — 炸物 Buffet 3P 結算公式驗算（`+285 / 0 / +130 = 415`）
- `qa_04_sakura_named_checkout_wave.jpg` — Cafe Sakura 5 人同時指名結帳連續進帳
- `qa_05_takeaway_red_timer_sundae_10.jpg` — Takeaway 紅圈緊急交聖代 `+10` 與點餐滿綠重置

### D. 社群與玩家教學來源（`./images/community/`，5 張）
- `community_01_messenger_call_entry.jpg` — Messenger 通話中啟動遊戲入口
- `community_02_messenger_game_picker.jpg` — Messenger「一起玩」遊戲選單
- `community_03_lobby_character_level_select.jpg` — 大廳＋角色自訂＋選關整合介面
- `community_04_diner_gameplay_negative_score_hud.jpg` — Diner 實玩紅字負分扣分證據
- `community_05_mobygames_cover.png` — 官方 1200×627 主視覺封面
