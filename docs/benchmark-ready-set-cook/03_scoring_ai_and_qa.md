# 03. 計分經濟公式、客人 AI 狀態機與商業 QA 驗收表

> **摘要**：本文件提供經 5 場跨主題實玩 100% 驗算之總分公式、各道菜定價、無連擊與負分實證、三模式客人 AI 狀態機（含綠／黃／紅實測耐心秒數），以及涵蓋原作所有已知 Bug 與多人競態之 8 大商業 QA 驗收標準。

---

## 1. 計分與經濟公式（5 場實玩 100% 驗算）

$$\text{TOTAL SCORE} = \text{EARNINGS} - |\text{LOSSES}| + \text{TABLE TIPS}$$

| 實玩場次 | EARNINGS | LOSSES | TABLE TIPS | TOTAL SCORE | 實證截圖 |
| --- | :---: | :---: | :---: | :---: | --- |
| Terrace（2P 義式內用） | `+180` | `-5` | `+85` | `260` | `yt_terrace_score_breakdown.jpg` |
| Diner（3P 義式內用） | `+200` | `0` | `+180` | `380` | `qa_02_diner_checkout_tip_15.jpg` |
| Takeaway（2P 外帶） | `+200` | `0` | `+0` | `200` | `yt_takeaway_3star_settlement.jpg` |
| 炸物 Buffet（3P） | `+285`（57×`+5`） | `0` | `+130` | `415` | `qa_03_buffet_3p_score_breakdown.jpg` |
| Cafe Sakura R1／R2（2P） | `+150`／`+150` | `0`／`0` | `+195`／`+220` | `345`／`370` | `qa_04_sakura_named_checkout_wave.jpg` |

### 1.1 菜色基礎分（`EARNINGS`）
- **飲料杯（直接拿取）**：**`+5`**
- **Buffet 自助餐夾取（每次）**：**`+5`**
- **冰淇淋聖代（Takeaway）**：**`+10`**（紅圈緊急狀態交付仍給完整 `+10`）
- **前菜／生菜沙拉（切菜免烤）**：**`+15`**
- **義式披薩（配料＋烤爐）**：**`+20`**
- **其他主題單品定價**：公開資料未揭露。

### 1.2 小費（`TABLE TIPS`）、扣分（`LOSSES`）、連擊與負分
- **桌邊小費**：內用／Buffet 客人用餐畢彈出金幣氣泡（或指名結帳），玩家點擊才入帳，皆為 **5 的倍數**（Diner 綠圈實測 `+15`；Cafe Sakura 5 人綠圈指名結帳平均 `+20`/人）。Takeaway 無座位故 `TABLE TIPS` 恆為 `+0`。小費與剩餘耐心之精確線性／階梯公式：**公開資料未揭露**。
- **扣分來源**：客人耐心歸零離席扣 **`-5`**；HUD 總分**確定可變負數**（實證紅字 `-5`、`-10`）。負分下限、以及燒焦／丟垃圾是否記入 `LOSSES`：**公開資料未揭露**（實玩未見燒焦或丟垃圾扣分跳字）。
- **連擊（Combo）**：**不存在**（全場所有計分皆為 5 的整數倍，無連擊 UI 或倍率欄）。
- **倒數 `0:00` 緩衝視窗**：實測 `0:00` 後有約 **2–4 秒**收尾緩衝，期間完成的上菜仍計分；但未點擊之結帳氣泡進入結算頁後**不自動補算**。

![Diner 3P 披薩 +20 跳字](./images/qa/qa_01_diner_pizza_20_popup.jpg)
![Diner 3P 綠圈結帳 +15 小費與留髒盤](./images/qa/qa_02_diner_checkout_tip_15.jpg)
![炸物 Buffet 3P 結算明細驗證](./images/qa/qa_03_buffet_3p_score_breakdown.jpg)
![Diner 實玩紅字負分扣分證據](./images/community/community_04_diner_gameplay_negative_score_hud.jpg)

---

## 2. 客人 AI 三模式狀態機與耐心規則

```mermaid
stateDiagram-v2
    [*] --> Spawning: 門口進場
    Spawning --> Seated_WaitOrder: 內用/外帶佔位
    Spawning --> Buffet_PickFood: Buffet 自助餐檯取餐（+5/次）

    state "內用（Italian）" as SitDown {
        Seated_WaitOrder --> Seated_WaitFood: 點擊「!」點餐（耐心重置滿綠）
        Seated_WaitFood --> Seated_Eating: 正確上菜（+EARNINGS）
        Seated_Eating --> Seated_WaitCheckout: 用餐畢彈出金幣氣泡
        Seated_WaitCheckout --> Leaving_DirtyPlate: 點擊結帳（+TABLE TIPS），留髒盤
    }

    state "外帶（Takeaway）" as Takeaway {
        Seated_WaitOrder --> Counter_WaitFood: 點擊「!」點餐（耐心重置滿綠）
        Counter_WaitFood --> Leaving_Clean: 交付餐點（+EARNINGS），無髒盤/小費
    }

    state "自助餐（Buffet / Cafe Sakura）" as Buffet {
        Buffet_PickFood --> Buffet_Eating: 端回餐桌用餐（缺菜則等待）
        Buffet_Eating --> Buffet_NamedCheckout: 彈出「金幣＋玩家名」指名結帳
        Buffet_NamedCheckout --> Leaving_DirtyPlate: 指定玩家結帳（+TABLE TIPS），留髒盤
    }

    Seated_WaitOrder --> Walkout_Loss: 耐心歸零（-5 LOSSES）
    Seated_WaitFood --> Walkout_Loss: 耐心歸零（-5 LOSSES）
    Counter_WaitFood --> Walkout_Loss: 耐心歸零（-5 LOSSES）
    Seated_WaitCheckout --> Walkout_Loss: 結帳超時
    Buffet_NamedCheckout --> Walkout_Loss: 指名結帳超時
    Leaving_DirtyPlate --> [*]: 收走髒盤才釋放桌位
    Leaving_Clean --> [*]: 櫃檯位即時釋放
    Walkout_Loss --> [*]
```

### 耐心條實測時間窗口
- **階段重置規則（關鍵）**：每次狀態推進（例如點 `!` 完成點餐進入等餐），圓餅耐心條**立刻重置回 100% 滿格綠色**。
- **等點餐（`!` 階段，Takeaway 實測）**：進場滿綠 → 約 **20 秒**轉黃 → 約 **24 秒**轉紅 → 至少撐過 **36 秒**（預估總長 **38–42 秒**）。
- **等上菜（`Order → Serve`，Diner 披薩實測）**：滿綠 → 約 **30–31 秒**轉黃 → 約 **45 秒**轉紅前（預估總長 **50–60 秒**）。
- **最後 30 秒倒數警告**：剩餘 `0:30` 時頂部計時器轉大字紅色警告；是否加速出客波次與用餐／結帳確切秒數常數：**公開資料未揭露**。

![Takeaway 紅圈緊急交付聖代 +10 與點餐滿綠重置實證](./images/qa/qa_05_takeaway_red_timer_sundae_10.jpg)

---

## 3. 商業規格邊界條件與 QA 驗收表（8 大必測項）

| 類別 | 邊界情境 | 原作問題／實證 | 《一鍋亂》商業規格與 QA 驗收標準（AC） |
| --- | --- | --- | --- |
| **1. 教學軟鎖** | 教學取盤順序異常 | MobyGames 玩家回報卡在 `Pick up a plate` | 教學步驟須具**狀態冪等＋防卡死重生盤子**，並提供「跳過教學」。 |
| **2. 延遲撿物卡死** | 網路延遲造成鍋具／食材無法拾取 | FB 社團回報多次 lag 撿不起食物與平底鍋 | 實作**伺服器權威物品鎖（TTL 自動釋放）＋狀態對帳**，逾時 >1.5s 自動回滾解鎖。 |
| **3. 多人同幀搶物** | 2+ 玩家同幀點擊同盤子／工作站 | 多人必發競態 | 採 **Server Timestamp 先到先得**，落敗端立即取消 `X` 與綠圈，嚴禁複製物品或雙鎖死。 |
| **4. 指名結帳斷線** | 指定玩家離線或掛機 | 公開資料未揭露原作處理 | 指定玩家離線或進入紅圈超時前，**自動轉為任意隊友可代結或重指派**，避免整桌卡死。 |
| **5. 盤子總數耗盡** | 盤子全髒或被丟進垃圾桶 | 盤子數量有限 | 丟垃圾桶**僅清食物、保留空盤**，驗證全場盤子總數守恆絕不歸零軟鎖。 |
| **6. `0:00` 原子結算** | 歸零瞬間上菜／結帳／離席同時發生 | 原作有 2–4 秒視窗，未點結帳不補算 | 統一於 `0:00.0` 鎖定新客與新扣分並**原子結算**，確保全體連線玩家看到完全一致總分。 |
| **7. 斷線重連與觀戰** | 玩家斷線手持關鍵盤具、房主離線 | 原作偶發閃退且斷線無法續玩 | 斷線時**手持物品自動歸還最近合法檯面**；房主離線自動移交；觀戰進出不重置對局。 |
| **8. 極端分數與版面** | 連續負分（`-10` 以下）或 4P 破千分 | 原作實測 `-10`、FB 高分 `805` | 驗證負分判 0★、負號對齊不破版、4 位數不溢位，且結算三欄加總嚴格等於 `TOTAL SCORE`。 |
