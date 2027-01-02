# ASSET REGISTER — 素材登記表

> 摘要：遊戲裡每一個會發佈出去的素材（模型、貼圖、圖示、字型、音效、音樂、文字）都在這裡登記一行：來源、授權、作者、是否用 AI。沒登記的素材不能合併進 main。這是可商業化與日後上架的前提（[ADR-0007](../decisions/0007-platform-interface.md)）。

## 規則
- 原創素材：作者寫實際製作者；授權寫「本專案所有」
- 第三方素材：必須可商用，同時登記到 [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md)
- 用了 AI（生成、修改、參考）要寫明工具與用途；平台上架時可能要申報
- 參考圖不進遊戲，也不在此登記；但要確認成品沒有複製參考圖的角色

## 登記表
| 檔案 | 類型 | 來源／作者 | 授權 | 用了 AI？ | 備註 |
|---|---|---|---|---|---|
| `src/client/render/models/**` | 3D 模型（廚師、帽子、食材、鍋具、工作站、場景） | 用程式碼拼出的幾何形狀，本專案製作 | 本專案所有 | 是：Claude Code 撰寫程式碼 | 暫代品，等 Blender 模型（分支 `art/3d-base`）完成後可直接替換 |
| `src/client/play/scene/fixtures.ts` | 3D 模型（補貨箱、補貨檯、冷藏櫃、飲料機、部分食材箱內容、爐台配件、砧板、組裝墊、外送機車） | 用程式碼拼出的幾何形狀，本專案製作 | 本專案所有 | 是：Claude Code 撰寫程式碼 | 不多下載模型檔；畫面裡和店面合併成一塊（問題 81） |
| `src/client/ui/**`、`public/**` 的圖示 | 介面圖示、網站圖示 | 用程式碼畫的 SVG，本專案製作 | 本專案所有 | 是：Claude Code 撰寫 | |
| `src/client/audio/sfx.ts` | 音效 | Web Audio 即時合成，沒有錄音或取樣，本專案製作 | 本專案所有 | 是：Claude Code 撰寫 | 沒有參考 `game-audio` skill |
| `src/client/audio/sfx.ts`（`bread`、`stock`、`pick`、`drink`、`iceCream`） | 音效（W17a 新增） | Web Audio 即時合成（`voices.ts`），沒有錄音或取樣，本專案製作 | 本專案所有 | 是：Gemini 撰寫 | 沒有參考 `game-audio` skill |
| `src/client/audio/sfx.ts`（`pizzaBox`、`cookOven`、`cookFryer`、`cookedOven`、`cookedFryer`、`impatient`、`step`）、`src/client/audio/index.ts`（`oven`、`fryer` 環境循環） | 音效（W17b 新增） | Web Audio 即時合成（`voices.ts`），沒有錄音或取樣，本專案製作 | 本專案所有 | 是：Antigravity 撰寫 | 沒有參考 `game-audio` skill（參考已確認授權之 `audio-design`、`plinkfx` 設計原則） |
| `assets/emotes-test/*.m4a`（八角色喊話聲，**測試版**：宇 2026-12-26 判 70 分先用，之後換正式版） | 音效 | Fish Audio 通用預設人聲（s2.1-pro-free，無 reference_id、非克隆特定真人）生成短句，逐角色升調柔化、六語氣切片 | **商用條款待核對**：正式版前確認 Fish 方案涵蓋遊戲商用，或換授權聲音包重出 | 是：Muse 生成加工 | 沒有用之前克隆的聲音、沒有抄其他遊戲素材 |
| `assets/music/*.m4a`（十一首） | 背景音樂（大廳、五家店主曲與最後 30 秒快版） | 原創旋律、和弦與編曲，用 `tools/music/` 的程式把真樂器錄音排成曲子；錄音來自 VCSL、VSCO-2-CE、karoryfer 的 sneakybass、shinyguitar、big-rusty-drums，版本見 [music/README.md](music/README.md) | 曲子本專案所有；錄音 CC0 1.0，可商用、不用標示 | 是：Claude Code 譜寫、編曲 | 沒有比對過歌曲資料庫 |
| `src/shared/levels/campaign.ts` | 關卡、菜名、文字 | 本專案製作 | 本專案所有 | 是：Claude Code 設計 | 菜色都是通用料理 |
| `assets/glb/shops/4-1-lite.glb`、`4-1.json` | 3D 模型（店面） | Claude（AI）用 `art/blender/` 的 Python 程式在 Blender 建模；W59（Antigravity）從 `shops-lite.glb`／`shops.json` 無損抽出 `shop_4-1*` 五個零件並壓縮；接進遊戲後窯底改深色 | 本專案所有 | 是：Claude Code 建模（W59 拆分） | 4-1 專用（11×9 加長版，從舊 `shops-lite.glb` 拆出，不含未使用的 4-2、4-3、5-1、5-2；原檔保留在店面分支） |
| `assets/glb/shops/4-2-lite.glb`、`4-2.json` | 3D 模型（店面） | Claude（AI）用 `art/blender/` 建模（`claude/shop-spaces-v1` `8eb611d`）；W63 無損抽出 `shop_4-2*` 五個零件並壓縮；接進遊戲後窯底改深色、飲料機換成和 4-4 同一台 | 本專案所有 | 是：Claude Code 建模（W63 拆分） | 4-2 專用（13×9 街角兩排座），宇 2026-12-25 22:32 核准 |
| `assets/glb/shops/4-3-lite.glb`、`4-3.json` | 3D 模型（店面） | Claude（AI）用 `art/blender/` 建模（`claude/shop-spaces-v1` `8eb611d`）；W63 無損抽出 `shop_4-3*` 五個零件；冰桶換成 `4-2-lite.glb` 裡同一台飲料機，加一個專用紅色 `cola`；接進遊戲後窯底改深色、飲料機換成和 4-4 同一台 | 本專案所有 | 是：Claude Code 建模（W63 拆分） | 4-3 專用（13×9 靠海的窗邊），宇 2026-12-25 22:32 核准店面 |
| `assets/glb/shops/4-4-lite.glb`、`4-4.json` | 3D 模型（店面） | Antigravity（AI）用 `art/blender/` 建模（`antigravity/w52-4-4` `27063cd`）；接進遊戲時把右側兩處裝飾披薩盒改成牛皮紙色加綁繩、窗口遮雨棚摺成櫃台前緣布簾 | 本專案所有 | 是：AI 建模 | 4-4 專用（13×8 外帶專賣） |
| `assets/glb/shops/5-1-lite.glb`、`5-1.json` | 3D 模型（店面） | Claude（AI）用 `art/blender/` 建模（`claude/shop-spaces-v1` `8eb611d`）；W63 無損抽出 `shop_5-1*` 五個零件並壓縮 | 本專案所有 | 是：Claude Code 建模（W63 拆分） | 5-1 專用（13×8 港邊第一盤），宇 2026-12-25 22:32 核准；炸鍋從 `kitchen-kit-lite.glb` 補放 |
| `assets/glb/shops/5-2-lite.glb`、`5-2.json` | 3D 模型（店面） | Claude（AI）用 `art/blender/` 建模（`claude/shop-spaces-v1` `8eb611d`）；W64 無損抽出 `shop_5-2*` 五個零件並壓縮 | 本專案所有 | 是：Claude Code 建模（W64 拆分） | 5-2 專用（13×8 草地俱樂部），宇 2026-12-25 22:32 核准 |
| `assets/glb/shops/5-3-lite.glb`、`5-3.json` | 3D 模型（店面） | Antigravity（AI）用 `art/blender/` 建模（`antigravity/w53-5-3` `873e7db`，W53） | 本專案所有 | 是：AI 建模 | 5-3 專用（13×8 花間小館），宇 2026-12-26 親自指派並審閱通過 |
| `assets/glb/shops/5-4-lite.glb`、`5-4.json` | 3D 模型（店面） | Antigravity（AI）用 `art/blender/` 建模（`antigravity/w51-5-4` `6f4d2ed`，W51） | 本專案所有 | 是：AI 建模 | 5-4 專用（13×9 燈籠夜席），宇 2026-12-26 親自指派並審閱通過；2027-01-02 Claude Code 改 `art/blender/shops_10.py`，用 `export_old_shop.py` 重建（問題 106，爐台前的高牆降成矮櫃） |
| `assets/glb/shops/5-6-lite.glb`、`5-6.json` | 3D 模型（店面） | Antigravity（AI）用 `art/blender/shops_7.py` 建模（`antigravity/w50-shop-5-6` `85321fc`，W50/W60，PR #80） | 本專案所有 | 是：AI 建模 | 5-6 專用（13×15 渡輪大餐，雙畫面），宇核准；0.1.5.1 接入並解鎖 |
| `assets/glb/dining/dining-lite.glb`、`dining.json` | 3D 模型（桌椅、門、地板） | Claude（AI）用 `art/blender/` 的 Python 程式在 Blender 建模（原始檔還在建模的工作分支），本專案製作 | 本專案所有 | 是：Claude Code 建模 | 目前只有 4-1 用 |
| `assets/glb/characters/dolls-lite.glb`、`dolls.json` | 3D 模型（公仔角色） | Claude（AI）用 `art/blender/` 的 Python 程式在 Blender 建模（原始檔還在建模的工作分支），本專案製作 | 本專案所有 | 是：Claude Code 建模 | 全部關卡和大廳都用，玩家自己選；荷包蛋、菇菇、番茄、小芽、冰淇淋，0.1.3 加上辣椒、飯糰、炸蝦（來源 `5e43705`） |
| `assets/glb/guests/guests-lite.glb`、`guests.json` | 3D 模型（豆豆人客人） | Claude（AI）用 `art/blender/` 的 Python 程式在 Blender 建模（原始檔還在建模的工作分支），本專案製作 | 本專案所有 | 是：Claude Code 建模 | 目前只有 4-1 用，六種顏色 |
| `assets/glb/guests/old-guests.glb` | 3D 模型（舊版店面和關卡縮圖的客人零件） | 從原本的 `characters/chef.glb` 只留客人用得到的零件（`chef.glb` 已移除），本專案製作 | 本專案所有 | 是：Claude Code | 還沒換新店面的關卡用；每一關都換成新客人後可刪 |
| `assets/glb/ingredients/foods-lite.glb`、`foods.json` | 3D 模型（食材、餐具） | Claude（AI）用 `art/blender/` 的 Python 程式在 Blender 建模（原始檔還在建模的工作分支），本專案製作 | 本專案所有 | 是：Claude Code 建模 | 全部關卡都用；沒有新模型的食材仍用 `items.glb` |
| `assets/glb/shops/tools.glb`、`tools.json` | 3D 模型（水槽、食材箱、砧板、盤架、垃圾桶） | Claude（AI）用 `art/blender/` 的 Python 程式在 Blender 建模（原始檔還在建模的工作分支），本專案製作 | 本專案所有 | 是：Claude Code 建模 | 目前只有 4-1 用；從第二版廚具檔挑出這五件，形狀沒改 |
| `assets/glb/kitchen/kitchen-kit-lite.glb` | 3D 模型（輕量版廚房設備，35 件） | Claude（AI）用 `art/blender/kit_lite.py` 在 Blender／Python 製作（來源 `cdc57ce`），本專案製作 | 本專案所有 | 是：Claude Code 建模 | W47 取代舊的 `kitchen-kit.glb`（223 KB → 147 KB），補齊炒鍋爐、煎台、炸爐、輸送帶、木箱等 15 件，並更新 `manifest.json` 到 57 色 |
| `assets/glb/shops/tables-lite.glb`、`tables.json` | 3D 模型（雙畫面大桌：`table_long5`、`table_big_round`、`table_big_deck`） | Claude（AI）用 `art/blender/shop_tables.py` 在 Blender／Python 製作（來源 `cdc57ce`），本專案製作 | 本專案所有 | 是：Claude Code 建模 | W47 接進 1-6、4-6、5-5 雙畫面店面 |
| `assets/glb/shops/1-1-lite.glb`、`1-1.json` | 3D 模型（1-1 第一碗湯新店面） | Antigravity（AI）於 `antigravity/redesign-shops`（`df565b6`）製作 | 本專案所有 | 是：AI 建模 | 取代舊 1-1 店面，進 1-1 才下載；2027-01-01 Claude Code 改 `art/blender/shops_redesign_alley.py` 重建，gltfpack 1.3.0 壓縮（問題 87，出餐段改成窗口）；2027-01-02 再重建一次（問題 100，店外轉角鋪面） |
| `assets/glb/shops/1-2-lite.glb`、`1-2.json` | 3D 模型（1-2 麵攤開張新店面） | Antigravity（AI）於 `antigravity/redesign-shops`（`df565b6`）製作 | 本專案所有 | 是：AI 建模 | 取代舊 1-2 店面，進 1-2 才下載；2027-01-01 Claude Code 改 `art/blender/shops_redesign_alley.py` 重建，gltfpack 1.3.0 壓縮（問題 87，出餐段改成窗口）；同日再重建一次（問題 97，左窗挪進高牆）；2027-01-02 Claude Code 改 `art/blender/shops_redesign_alley.py` 重建（問題 100，矮牆和轉角收邊） |
| `assets/glb/shops/1-3-lite.glb`、`1-3.json` | 3D 模型（1-3 坐滿了新店面） | Antigravity（AI）於 `antigravity/redesign-shops`（`df565b6`）製作 | 本專案所有 | 是：AI 建模 | 取代舊 1-3 店面，進 1-3 才下載；2027-01-02 Claude Code 改 `art/blender/shops_redesign_alley.py` 重建（問題 100，矮牆和轉角收邊）；2027-01-02 用 `art/blender/shops_redesign_*.py` 重建（加檯面，問題 103） |
| `assets/glb/shops/1-4-lite.glb`、`1-4.json` | 3D 模型（1-4 後巷廚房新店面） | Antigravity（AI）於 `antigravity/redesign-shops`（`df565b6`）製作 | 本專案所有 | 是：AI 建模 | 取代舊 1-4 店面（雙區），進 1-4 才下載；2027-01-02 Claude Code 改 `art/blender/shops_redesign_alley.py` 重建（問題 100，店外轉角鋪面）；問題 106（抽油煙機改淺）；2027-01-02 用 `art/blender/shops_redesign_*.py` 重建（加檯面，問題 103） |
| `assets/glb/shops/2-1-lite.glb`、`2-1.json` | 3D 模型（2-1 鐵門拉開新店面） | Antigravity（AI）於 `antigravity/redesign-shops`（`df565b6`）製作 | 本專案所有 | 是：AI 建模 | 取代舊 2-1 店面，進 2-1 才下載；2027-01-02 Claude Code 改 `art/blender/shops_redesign_breakfast.py` 重建（問題 100，店外轉角鋪面） |
| `assets/glb/shops/2-2-lite.glb`、`2-2.json` | 3D 模型（2-2 早八的隊伍新店面） | Antigravity（AI）於 `antigravity/redesign-shops`（`df565b6`）製作 | 本專案所有 | 是：AI 建模 | 取代舊 2-2 店面，進 2-2 才下載；2027-01-02 Claude Code 改 `art/blender/shops_redesign_breakfast.py` 重建（問題 100，外帶窗） |
| `assets/glb/shops/2-3-lite.glb`、`2-3.json` | 3D 模型（2-3 路邊機車新店面） | Antigravity（AI）於 `antigravity/redesign-shops`（`df565b6`）製作 | 本專案所有 | 是：AI 建模 | 取代舊 2-3 店面，進 2-3 才下載；2027-01-02 Claude Code 改 `art/blender/shops_redesign_15_23.py` 重建（問題 100，外帶窗和隔牆）；2027-01-02 用 `art/blender/shops_redesign_*.py` 重建（加檯面，問題 103） |
| `assets/glb/shops/2-4-lite.glb`、`2-4.json` | 3D 模型（2-4 前後場新店面） | Antigravity（AI）於 `antigravity/redesign-shops`（`df565b6`）製作 | 本專案所有 | 是：AI 建模 | 取代舊 2-4 店面，進 2-4 才下載；2027-01-02 Claude Code 改 `art/blender/shops_redesign_breakfast.py` 重建（問題 100，外帶窗、矮牆、地板可走範圍） |
| `assets/glb/shops/2-5-lite.glb`、`2-5.json` | 3D 模型（2-5 校門口新店面） | Antigravity（AI）於 `antigravity/redesign-shops`（`df565b6`）製作 | 本專案所有 | 是：AI 建模 | 取代舊 2-5 店面（雙區），進 2-5 才下載；2027-01-02 Claude Code 改 `art/blender/shops_redesign_breakfast.py` 重建（問題 100，店外轉角鋪面）；問題 107（攤車、矮磚牆、菜單架）；2027-01-02 用 `art/blender/shops_redesign_*.py` 重建（加檯面，問題 103） |
| `assets/glb/shops/2-6-lite.glb`、`2-6.json` | 3D 模型（2-6 週末早午餐新店面） | Antigravity（AI）於 `antigravity/redesign-shops`（`e59d8ff`，2F 花盆修正 v8）製作 | 本專案所有 | 是：AI 建模 | 取代舊 2-6 店面（雙層）；進 2-6 才下載；2027-01-02 Claude Code 改 `art/blender/shops_redesign_breakfast.py` 重建（問題 100，外帶窗和左下角） |
| `assets/glb/shops/1-5-lite.glb`、`1-5.json` | 3D 模型（1-5 樓中樓雙層新店面） | Antigravity（AI）於 `antigravity/redesign-shops`（`df565b6`）製作 | 本專案所有 | 是：AI 建模 | 取代舊 1-5 店面（`235.4 KB` gz，依 ADR-0062 宇 2026-12-30 核准先接入）；2027-01-02 Claude Code 改 `art/blender/shops_redesign_15_23.py` 重建（問題 100，店外轉角鋪面）；問題 106（抽油煙機改淺） |
| `assets/glb/shops/1-6-lite.glb`、`1-6.json` | 3D 模型（1-6 巷口黃金夜雙層新店面） | Antigravity（AI）於 `antigravity/redesign-shops`（`df565b6`）製作 | 本專案所有 | 是：AI 建模 | 取代舊 1-6 店面，進 1-6 才下載；2027-01-02 Claude Code 改 `art/blender/shops_redesign_alley.py` 重建（問題 100，矮牆和轉角收邊）；2027-01-02 用 `art/blender/shops_redesign_*.py` 重建（加檯面，問題 103） |
| `assets/glb/shops/3-6-lite.glb`、`3-6.json` | 3D 模型（3-6 校慶午餐雙畫面店面） | Claude（AI）用 `art/blender/shops_6.py` 在 Blender／Python 製作（來源 `cdc57ce`），本專案製作 | 本專案所有 | 是：Claude Code 建模 | W47 接入；無門（`door: null`），站位客人在第 8 排 |
| `assets/glb/shops/4-5-lite.glb`、`4-5.json` | 3D 模型（4-5 露台晚餐雙畫面店面） | Claude（AI）用 `art/blender/shops_4.py` 在 Blender／Python 製作（來源 `cdc57ce`），本專案製作；接進遊戲後窯底改深色 | 本專案所有 | 是：Claude Code 建模 | W47 接入；測試版暫鎖（ADR-0048），只載進關才下載；2027-01-02 照新地圖用 `bpy` 套件重建（問題 102） |
| `assets/glb/shops/4-6-lite.glb`、`4-6.json` | 3D 模型（4-6 商場美食廣場雙畫面店面） | Claude（AI）用 `art/blender/shops_4.py` 在 Blender／Python 製作（來源 `cdc57ce`），本專案製作；接進遊戲後窯底改深色 | 本專案所有 | 是：Claude Code 建模 | W47 接入；測試版暫鎖（ADR-0048），只載進關才下載；2027-01-02 照新地圖用 `bpy` 套件重建（問題 102） |
| `assets/glb/shops/5-5-lite.glb`、`5-5.json` | 3D 模型（5-5 炸物碼頭雙畫面店面） | Claude（AI）用 `art/blender/shops_5.py` 在 Blender／Python 製作（來源 `cdc57ce`），本專案製作 | 本專案所有 | 是：Claude Code 建模 | W47 接入；測試版暫鎖（ADR-0048），只載進關才下載；2027-01-02 照新地圖用 `bpy` 套件重建（問題 102） |
| `assets/thumbs/*.webp`（十二張） | 關卡縮圖（新店面照片） | 本專案製作：用 `tools/thumbs/make-thumbs.mjs` 在遊戲裡逐關拍新店面模型 | 本專案所有 | 是：Muse 撰寫拍攝腳本 | 450×300，每張 13–19 KB；店面改版要重跑腳本（ADR-0061） |
| `src/client/play/fonts/*.woff2` | 介面字型 | 昭源環方 Chiron GoRound TC，The Chiron GoRound TC Project Authors | SIL OFL 1.1（可商用，不能單獨賣字型） | 否 | 只留用得到的字；`ui-*` 是介面的字，`name-*` 是玩家名字的常用字，用到才下載 |
| `public/apple-touch-icon.png`、`public/icon-192.png`、`public/icon-512.png`、`public/manifest.webmanifest` | 正式 App 主畫面圖示（問題 6） | 基於本專案原創第四版角色（香菇、番茄、荷包蛋、冰淇淋）生成，宇 2026-12-25 親選核准 | 本專案所有 | 是：依本專案角色圖 AI 生成 | 180×180／192×192／512×512 PNG；未包含任何第三方 IP |

## 待解決的授權問題
| 項目 | 問題 | 狀態 |
|---|---|---|
| `.claude/skills/game-audio` | 上游 repo 沒有 LICENSE 檔，只有 README 與 SKILL.md 寫 MIT、package.json 寫 ISC。僅開發參考用；若照它寫遊戲音效程式，商業發佈前要向作者確認或自行重寫 | 遊戲音效已自行重寫、未參考它，不影響發佈；skill 本身仍待確認 |
