# 02. 全主題關卡、動態難度縮放與商業系統規格

> **摘要**：本文件彙整《Ready, Set, Cook!》全部主題與關卡清單、零門檻解鎖機制、1P–4P 動態難度與實測星級門檻，以及大廳、房主踢人、觀戰模式與雙端 4:3 安全區技術規格。

---

## 1. 全部主題與關卡清單

- **核心主題架構**：2022 初始版包含 **`ITALIAN`（6 關）** 與 **`BUFFET`（6 關）** 兩大主題；後期行動／更新版另具 **`FAST FOOD`** 教學與外帶玩法模組（見 `HOW TO PLAY: FAST FOOD`）。

### 1.1 `ITALIAN` 義式主題（6 關，100% 實證）
1. `OPENING` — `[INTRODUCTION]`
2. `DINER` — `[EASY]`
3. `BEACHHOUSE` — `[MEDIUM]`
4. `TERRACE` — `[MEDIUM]`
5. `TAKEAWAY` — `[HARD]`
6. `MALL` — `[HARD]`

### 1.2 `BUFFET` 自助餐主題（6 關）
- **第一排（100% 實證）**：1. `WATERFRONT` `[EASY]`、2. `COUNTRY CLUB` `[MEDIUM]`、3. `CAFE SAKURA` `[MEDIUM]`（玩家公認最難）。
- **第二排（3 關）**：大廳截圖可見 3 枚圖示（紅燈籠／鍋物、炸物筒、遊輪／河輪），社群提及 `Riverboat` 與 `Food Factory`，但因影片未捲動至底端，**第二排 3 關與 `FAST FOOD` 完整官方英文關名與難度標籤：公開資料未揭露**。

![Italian 6 關大廳與難度標籤](./images/official/yt_lobby_italian_6levels_v116.jpg)
![Buffet 大廳、觀戰切換與零門檻直開](./images/official/yt_lobby_buffet_levels_and_kick.jpg)

---

## 2. 解鎖規則與 1–4 人動態難度

### 2.1 零門檻解鎖（Zero-Gate Unlock）
- **全關卡無鎖頭直開**：即使所有關卡均為 `0/3` 星，玩家仍可直接任選任一主題與關卡開局，貼合聚會／通話「即開即玩」商業需求。
- 每關左側顯示 3 枚星槽（灰星 → 金星）；未選關前右下 `START` 呈灰色禁用，選關後顯示預覽縮圖並啟用綠色 `START`。各主題旁附橘色 `?` 鍵開啟 3 格圖文教學卡。

### 2.2 Solo（1P）vs CO-OP（2–4P）與已實證星級門檻
- 2022 初版僅限 2–4 人；後期於大廳左上角新增 **粉紅單人（Solo）** 與 **藍色合作（`CO-OP`）** 雙分頁。

| 關卡 | 人數 | 1★ | 2★ | 3★ | 實測總分／備註 |
| --- | :---: | :---: | :---: | :---: | --- |
| `OPENING` | 3P | `20` | `35` | `50` | 實測 `140` 分 3★ |
| `DINER` | 2P | `50` | `125` | `200` | 實測 `330` 分 `NEW BEST!` 3★ |
| `TAKEAWAY` | 2P | `75` | `150` | ≤`200` | 實測 `200` 分 3★（FB 高分 `360`） |
| `CAFE SAKURA` | 2P | `150` | `250` | `350` | 實測 `370` 分 3★ |
| `BUFFET`（3P 局） | 3P | `150` | 動態遮擋 | ≤`415` | 實測 `415` 分 3★ |

- **公開資料未揭露**：1P / 2P / 3P / 4P 同關卡精確縮放倍率公式、出客間隔秒數曲線、波次上限表，以及全場最後一客結帳後是否必然提前結束（單局倒數多為 `3:30–4:00`）。

![單人與合作 CO-OP 大廳分頁](./images/official/hkppl_02.jpeg)
![快餐主題 HOW TO PLAY 三格教學](./images/official/hkppl_01.jpeg)

---

## 3. 商業級系統、觀戰與雙端安全區規格

### 3.1 大廳、房主權限與觀戰（Spectators）
- **最多 4 人同場**：左側「YOU」自訂欄（膚色／帽子／`RANDOMIZE`）＋下方 3 個隊友槽（空位顯示 `+ INVITE!`）。
- **房主踢人**：隊友槽右下角設**橘色「靴子」踢人鈕**，房主同時握有選關與 `START` 權限。
- **觀戰模式**：大廳頂部常駐 `PLAY / SPECTATORS` 切換鈕，允許超額成員或暫不操作者觀戰。
- **公開資料未揭露**：對局中途踢人／斷線重連之物品回收細節、觀戰者能否中途熱插拔頂替空位，以及星數紀錄究竟綁定個人帳號或群組 Context。

### 3.2 雙端架構、效能與 4:3 安全區規格
- **效能基準（Unity × Coatsink 案例）**：採 **雙構建系統（桌機／行動端分包）**、AssetBundles／Addressables、Brotli 壓縮與 IL2CPP High Managed Stripping（Wasm 縮減 4 MB、載入加速 25%）。
- **桌機安全區**：主廚房採近似 **4:3 置中主視口**，外圍預留視訊頭像列與底部通話控制列空間，確保上緣 HUD 與下緣食譜列零遮擋。
- **手機橫向安全區**：採 **固定 4:3 核心廚房視口＋左右水藍色底紋留白（Pillarbox）**，左側留白剛好承接視訊頭像浮窗。是否支援純手機直向（Portrait）重排：**公開資料未揭露**。

![桌機版 Messenger 通話安全區與完整 HUD](./images/official/unity_01_hero.png)
![Waterfront 固定 4:3 視口與左右安全留白](./images/official/yt_buffet_waterfront_4to3_safearea.jpg)
