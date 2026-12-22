# COMPARISON — 知名同類遊戲比較與採用清單

> 摘要：比較 Overcooked、PlateUp!、Diner Dash／Cooking Dash、Cooking Fever 等成熟作品，挑出一鍋亂要採用和避開的做法。操作不在討論範圍：點擊移動已定案（[ADR-0003](../decisions/0003-tap-to-move-controls.md)）。
> 先看 §1 評分與難度。關卡變化的部分接著補在 §2 之後。

狀態：進行中（2026-12-23）。只學機制與方法，不用別人的名稱、美術或地圖（[ADR-0004](../decisions/0004-original-ip-only.md)）。

**標記**：【查】來源寫的；【算】我們用來源資料算的；【推】我們的推論；【模擬】電腦模擬，不是真人；【查無】找過沒找到。來源代號見文末，內容多由網頁摘要讀取，沒有自己玩過逐項核對。

## 1. 評分與難度

### 1.1 結論
1. **扣分維持現在的數字**：客人離開 −10、燒焦 −5、同一失誤最多 −10、送錯和丟食材 0。落在同類遊戲溫和的一端，又有感覺。
2. **三星門檻改成「每個難度階段 × 人數」各一組**，不要四個階段共用同一組比例。現在的數字會讓入門關太容易三星。
3. **目標**：一般朋友團第一次玩新關卡，3★ 約 10–40%；練過之後約 60–95%。1★ 幾乎人人有。
4. **不做連擊倍率**。快送小費已經夠用。
5. 真人試玩後，門檻用實測分數重訂，不再用公式猜。

### 1.2 別人怎麼扣分
| 遊戲 | 客人離開／訂單過期 | 燒焦 | 送錯、浪費 | 快送與連擊 |
|---|---|---|---|---|
| Overcooked 1 | 每單 +20，過期 **−10**【查 C1】 | 沒有寫要扣分；鍋子要清空【查 C1】 | 沒寫【查無】 | 剩餘時間越多小費越高【查 C1】 |
| Overcooked 2 | 會扣，玩家不確定是多少【查 C2】 | 【查無】 | 送錯順序會斷連擊【查 C3】 | 照順序送，倍率最高 4 倍【查 C2、C4】 |
| PlateUp! | 任何一位客人等到離開，**整局直接結束**【查 C5】 | 會起火蔓延【查 C5】 | 丟掉重做，只賠時間【推】 | 沒有星數，看撐幾天【查 C5】 |
| Cooking Dash | **−200**，而一次送餐動作從 10 分起算【查 C6】 | 沒扣，火候剛好另加 75【查 C6】 | 丟一份 **−30**【查 C6】 | 連續做同一種動作有加成【查 C6】 |
| Diner Dash 5 | 大量扣分，走掉超過 2 位直接失敗【查 C7】 | 沒有烹飪 | — | 連續收帳、上菜有加成【查 C7】 |
| Cooking Fever | 少賺；部分關卡限制不能漏客人【查 C8】 | 丟掉才賠；部分關卡限制不能燒焦【查 C8】 | 同左 | 連續服務多位有加成，一般關影響小【查 C8】 |
| **一鍋亂（現行）** | **−10** | **−5** | 0 | 綠 +50%、黃 +25% |

**玩家怎麼看**
- PlateUp! 一個失誤就全沒了，評論說後期重來「很快就膩」【查 C9】，任天堂平台的評論也說一盤沒送到就結束很痛【查 C10】。
- Overcooked 開發者一開始做的是三條命，試玩的人「從頭到尾像快溺水」，後來改成限時賺錢【查 C11、C12】。
- 所以：**扣分可以有，單一失誤不可以毀掉一局**【推】。漏一單時我們除了 −10，也少賺那道菜和小費，入門關一單約虧 40 分、進階關約 70 分，已經夠痛。

### 1.3 別人怎麼訂三星
**Overcooked 的方法**【查 C12】：記錄每關「能拿到的最高分」和「各種人數、各種程度隊伍的平均分」，在兩者之間訂門檻；越後面的關卡，門檻越靠近最高分。1、2、3、4 人各有一組【查 C13】。改一次跑步或切菜速度，全部門檻都要重訂【查 C13】。

**實際數字**，我們從玩家整理的表【查 C14】算出 2 人局的中位數【算】。把 4★（需要幾乎完美）當作 100%：

| Overcooked 2 | 1★ | 2★ | 3★ | 4★ |
|---|---|---|---|---|
| 本篇 35 關 | 26% | 34% | **46%** | 100% |
| 後來的付費與活動關卡，45 關 | 19% | 41% | **65%** | 100% |

本篇和後來的關卡是一個很好的對照：
- 本篇的 3★ 太低，玩家抱怨「太簡單」「第一次就三星」「失誤好幾次還是三星」【查 C15】，媒體也說跑壞了還有一兩顆星【查 C16】。本篇 2★ 和 3★ 只差一點，拉不開。
- 後來的關卡把 1★ 降低、3★ 提高，三顆星間隔平均，而且幾乎每關都用同一組比例【算】。
- 4★ 是另外加的，直接拿論壇玩家的高分來訂【查 C17】，結果很多人說不可能、一定要完美【查 C17、C18】。

**我們學到的**【推】：1★ 要低、三顆星間隔要拉開、3★ 訂在「熟練隊伍做得到、不必完美」的位置，不要用高手的分數當標準。

**人數**：三星門檻中位數，本篇 2 人是單人的 1.4 倍、3 和 4 人 1.7 倍；後來的關卡是 1.7、2.0、2.2 倍【算】。我們的 M 是約 1.8、2.2、2.8 倍，方向相同。

**不要用星數擋進度**：有家長說孩子常只拿到二星，劇情卡了一年多，玩到灰心；也有玩家說續作的星數要求已經寬鬆很多【查 C17】。我們 1★ 解鎖、失敗兩次也解鎖，維持。

**星星真的讓人重玩嗎**：一個 626 人的益智遊戲實驗，沒有星星時 15.6% 的人會重玩過的關卡，有三星時是 35.4%【查 C19】。

### 1.4 難度怎麼調
- Overcooked 開發者：難度來自「事情比人多」，不是操作難；食譜變難時，廚房就要變簡單一點【查 C11】；每關都用 1、2、3、4 人各試【查 C20】。
- Candy Crush：不是一路變難，**難關後面常接一關輕鬆的**；上線前先用機器人估過關率，只當參考，最後看真人【查 C21】。
- 「接近成功」的失敗才會想再來一次：做法是讓玩家到最後都還有機會【查 C22】。
- 輔助模式：Overcooked 合輯可以延長時間、訂單放慢、跳關、加分【查 C23】。
- 【查無】廚房類遊戲公開的目標過關率或三星率。找到的都是自己的數據方法，沒有數字。

### 1.5 檢查我們現在的門檻【模擬】
[`score_sim.py`](sim/score_sim.py) 假設全隊程度相同。這裡用 [`star_fit.py`](sim/star_fit.py) 讓每隊、每人有落差再跑一次，每格 800 局。表中是**一般朋友團第一次玩／練過的團**拿到 3★ 的比例：

| 階段 | 1 人 | 2 人 | 3 人 | 4 人 | 問題 |
|---|---|---|---|---|---|
| 入門 | 90／100 | 92／100 | 81／100 | 70／100 | 太容易，隨便就三星 |
| 進階 | 46／88 | 35／93 | 58／99 | 68／100 | 3、4 人太容易 |
| 機關 | 18／60 | 6／58 | 6／61 | 15／81 | 2、3 人偏難 |
| 挑戰 | 24／75 | 11／61 | 29／86 | 34／95 | 大致可以 |

原因：四個階段共用同一組比例，但入門關訂單鬆，大家都能接近滿分；機關關走路多，分數本來就低。

### 1.6 建議的門檻
佔 M 的比例，寫成 1★／2★／3★：

| 階段 | 1 人 | 2 人 | 3 人 | 4 人 |
|---|---|---|---|---|
| 入門 | 20／65／100 | 20／65／100 | 25／70／105 | 25／75／105 |
| 進階 | 20／60／90 | 20／60／90 | 25／70／105 | 25／80／115 |
| 機關 | 20／55／85 | 20／50／80 | 25／60／90 | 25／70／100 |
| 挑戰 | 20／55／85 | 20／50／80 | 25／60／95 | 25／70／105 |

超過 100% 拿得到，因為做得快會提早來新客人（[BENCHMARK §6.2](BENCHMARK.md)）。

改完後【模擬】，3 個數字是 1★／2★／3★ 的達成率（%）：

| 階段（2 人） | 新手團 | 一般團第一次 | 練過的團 | 熟練團 |
|---|---|---|---|---|
| 入門 | 100／85／1 | 100／100／29 | 100／100／88 | 100／100／99 |
| 進階 | 94／14／0 | 100／85／25 | 100／100／85 | 100／100／99 |
| 機關 | 80／11／0 | 100／82／25 | 100／100／84 | 100／100／99 |
| 挑戰 | 89／15／0 | 100／84／20 | 100／99／74 | 100／100／98 |

16 格合計：一般團第一次 3★ 是 11–40%，練過的團 60–95%。這符合「1、2、3 星分得開，三星比二星難一點，不會太難，也不會隨便就過」。

限制：玩家程度是假設的；走路時間不是照真實地圖。**地圖定案後要用每關自己的 W 重跑，試玩後用真人分數換掉。**

### 1.7 給實作與試玩的規則
1. `starRatio` 改成「階段 → 人數 → 三個比例」，關卡檔可以單獨覆寫。
2. 每局記下關卡、人數、分數、漏單、燒焦、是第幾次玩。每格滿 20 局後：
   - 2★ = 第一次玩的隊伍約 80% 做得到的分數
   - 3★ = 第一次玩約 20%、玩過 3 次以上約 70% 做得到的分數
   - 1★ = 所有隊伍約 95% 做得到的分數
3. 門檻只往下調不影響舊星；往上調時舊星保留（BENCHMARK §7 已有）。
4. **每個場地的 6 關難度不要一直線上升**：第 4 關引進大廚房時，菜色先變簡單；第 6 關最難，但前面一關留喘息。
5. **「第一道菜送出才開始計時」要設上限 60 秒**，超過就自動開始。 Overcooked 2 也這樣做，但玩家發現可以先囤一堆菜再開始，自稱能拿到該關上限的好幾倍【查 C24】。有新食譜的關卡都可以用，不只第 1 關。
6. 輔助選項放房間設定，v1.1 再做：時間 +25%、耐心 +25%。開了就在紀錄上標示，照樣算過關。

### 1.8 評分：採用與避開
| 採用 | 理由 |
|---|---|
| 分數看剩餘耐心給小費 | 三款都有，直覺，點擊操作也做得到 |
| 每個人數各自的門檻 | Overcooked 官方做法 |
| 三星間隔拉開，3★ 是熟練而非完美 | 本篇太鬆、4★ 太緊，兩邊都有人抱怨 |
| 結算寫出扣了什麼、離下一星差幾分 | 讓失敗看得懂，想再來一次【推】 |

| 避開 | 理由 |
|---|---|
| 漏一位客人就整局失敗 | PlateUp! 的主要挫折；朋友之間會互相怪 |
| 照順序出餐才有倍率 | 分數差距被放大好幾倍，門檻難訂；網路慢的朋友會害全隊斷連擊【推】 |
| 拿高手分數當 3★ | 玩家說 Overcooked 2 的 4★ 是這樣訂的，被罵不合理 |
| 用星數擋住劇情或場地 | 有孩子卡關一年多 |
| 送錯菜再扣分 | 點擊操作可能誤點，已經賠了時間【推】 |

## 來源（評分與難度）
| 代號 | 來源 |
|---|---|
| C1 | [TrueAchievements：Overcooked 攻略](https://www.trueachievements.com/game/Overcooked/walkthrough/2) |
| C2 | [Steam 指南：Overcooked 2 General guide](https://steamcommunity.com/sharedfiles/filedetails/?id=1700450005)（玩家寫，作者自己標示罰分不確定） |
| C3 | [Bloxodes：Overcooked 2 廚房表](https://bloxodes.com/wiki/overcooked-2/story-kitchens)、[Steam 討論：四星技巧](https://steamcommunity.com/app/728880/discussions/0/1652171126130895739) |
| C4 | [Game Rant：四星攻略](https://gamerant.com/overcooked-2-how-to-get-four-stars/) |
| C5 | [TV Tropes：PlateUp!](https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/PlateUp) |
| C6 | [Gamezebo：Cooking Dash DinerTown Studios](https://www.gamezebo.com/walkthroughs/cooking-dash-dinertown-studios-walkthrough/) |
| C7 | [AOL／Gamezebo：Diner Dash 5](https://www.aol.com/2013/04/23/diner-dash-5-boom-walkthrough-cheats-tips-guide/) |
| C8 | [Level Winner：Cooking Fever](https://www.levelwinner.com/cooking-fever-beginners-guide-tips-cheats-strategies/) |
| C9 | [TheGamer：PlateUp! 評論](https://www.thegamer.com/plate-up-review-pc/) |
| C10 | [Nintendo Life：PlateUp! 評論](https://nintendolife.com/reviews/switch-eshop/plateup) |
| C11 | [MCV：Overcooked 開發回顧](https://mcvuk.com/the-develop-post-mortem-overcooked/) |
| C12 | [Cane and Rinse：Ghost Town Games 訪談](https://caneandrinse.com/ghost-town-games/) |
| C13 | [Game Developer：Road to the IGF，Overcooked](https://gamedeveloper.com/design/road-to-the-igf-ghost-town-games-i-overcooked-i-) |
| C14 | [Steam 指南：Overcooked 2 各關門檻](https://steamcommunity.com/sharedfiles/filedetails/?id=1832823209)（玩家整理，遊戲更新後可能不同） |
| C15 | [Steam 討論：三星太簡單](https://steamcommunity.com/app/728880/discussions/0/1745594817426863062) |
| C16 | [Game Informer：Overcooked 2 評論](https://www.gameinformer.com/review/overcooked-2/another-tasty-bite-thats-easier-to-chew) |
| C17 | [Steam 討論：三星與卡關、四星怎麼訂](https://steamcommunity.com/app/728880/discussions/0/1745594817431005032)（四星來源是玩家說法） |
| C18 | [Steam 討論：1-1 四星](https://steamcommunity.com/app/728880/discussions/0/1735462352496508693) |
| C19 | [PMC5659622：星等與重置對益智遊戲的影響](https://pmc.ncbi.nlm.nih.gov/articles/PMC5659622) |
| C20 | [Push Square：Overcooked 2 開發者訪談](https://pushsquare.com/news/2018/08/interview_chewing_the_fat_with_overcooked_2_developer_ghost_town_games) |
| C21 | [PocketGamer.biz：Candy Crush 的難度設計](https://www.pocketgamer.biz/crafting-candy-crushs-difficulty-blockers-level-design-ai-and-the-complexity-staircase) |
| C22 | [PocketGamer.biz：SayGames 的難度平衡](https://www.pocketgamer.biz/how-saygames-uses-game-analytics-to-balance-difficulty-in-hybrid-puzzle-games/) |
| C23 | [Netflix 說明：Overcooked 輔助模式](https://games-netflix.helpshift.com/hc/en/56-overcooked-all-you-can-eat/faq/1816-what-is-assist-mode) |
| C24 | [Steam 討論：先囤菜再開始計時](https://steamcommunity.com/app/728880/discussions/0/2692512878707522319) |
