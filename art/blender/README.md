# 店面建模腳本

> 摘要：線上每間店是哪個腳本做的、各分支版本不同時選了哪份和理由、哪些還沒驗證。怎麼做一間新店看 [shop-modeling](../../.claude/skills/shop-modeling/SKILL.md)。

2026-12-31 把散在各分支的店面腳本和共用工具收進來。沒有重做、覆蓋任何 GLB。

## 1. 哪個腳本做哪間店
「重建比對」是 `compare_live.py` 的結果：不用 Blender 建一次，拿三角形數和地圖資料對照 `assets/glb/shops/<關>.json`。改了共用零件要重跑，原本「相同」的不能變。

| 關 | 腳本 | 重建比對 |
|---|---|---|
| 1-1～1-4、1-6 | `shops_redesign_alley.py` | 相同 |
| 1-5、2-3 | `shops_redesign_15_23.py` | 相同 |
| 2-1、2-2、2-4～2-6 | `shops_redesign_breakfast.py` | 相同 |
| 3-6 | `shops_6.py`（經 `shop_zones.py`） | 兩區多 29、52 個 |
| 4-1、5-1 | `shops.py` | 多 23、24 個 |
| 4-2、5-2 | `shops_2.py` | 只有地圖資料可比（JSON 只記輕量版） |
| 4-3 | `shops_2.py` | 多 25 個 |
| 4-4 | `shops_8.py` | 多 34 個 |
| 4-5、4-6 | `shops_3.py`（經 `shop_zones.py`） | 只有地圖資料可比 |
| 5-3 | `shops_9.py` | 只有地圖資料可比 |
| 5-4 | `shops_10.py` | 店內多 47、店外多 6 個（2027-01-02 問題 106 起用 `export_old_shop.py` 重建） |
| 5-5 | `shops_4.py`（經 `shop_zones.py`） | 只有地圖資料可比 |
| 5-6 | `shops_7.py`（經 `shop_zones.py`） | 只有地圖資料可比 |

2027-01-01 接上 0.1.6.2 後全部重跑過：1-1 因為問題 87 用腳本版本重建過，現在相同；其他結果不變。

2027-01-02（問題 100）第 1、2 章 12 間都用腳本重建過，三角形數全部相同。外帶窗、矮牆、轉角小柱的共用零件在 `takeaway_window.py`。

多出的 23～52 個推測是相容層切面方式和 Blender 不同；沒有用 Blender 證實。比對只看數量和地圖，**看不出顏色和位置有沒有不同**。

## 2. 重建前一定要知道：線上有腳本裡沒有的修改
| 關 | 修改 | 在哪裡 |
|---|---|---|
| 4-1、4-3 | 窯底改深色 | 直接改 GLB（`e704865`） |
| 4-4 | 遮棚摺成布簾、兩個紙盒改色 | 直接改 GLB（`1fcfcc1`） |
| 4-2、4-5、4-6 | 窯底、木箱內容、4-2 飲料機 | 遊戲載入時修（`theme-model.ts` 的 `withShopPropRepairs`） |

拿重建的模型換掉線上的店之前，先把同一列的修改寫進腳本，不然會退回舊樣子。

## 3. 各分支版本不同時選了哪份
| 檔案 | 選哪份 | 理由 |
|---|---|---|
| 沒列在下面的共用檔（`shopkit`、`shop_base`、`shop_parts*`、`dining`、`doors`、`sdf`、`qa_shops` 等） | `antigravity/crew-shops-0151` | 從 `claude/shop-spaces-v1` 到各店面分支內容相同 |
| `shop_parts_5.py`、`shops_breakfast_v2.py` | `antigravity/redesign-shops` | 綠球花盆改成葉子和花；1、2 主題店面用這版做 |
| `redesign_kit_v2.py`、`shops_redesign_*.py`、`no_bpy_shim.py`、`art/redesign/maps/` | `antigravity/redesign-shops` | 線上 1-x、2-x 的來源 |
| `shops_2.py`、`shops_3.py`、`shops_4.py`、`shops_7.py` | `crew-shops-0151` | 線上 4-x、5-x 是這版。`compact-shops-44-55-46-blender` 和 `shop-*-all` 的版本配的是沒合併的縮小地圖 |
| `shops_8.py` | `antigravity/w52-4-4` | 線上 4-4 |
| `shops_10.py` | `antigravity/w51-5-4` | 線上 5-4，只有這條有 |
| `shops.py` 的 `shop_4_1`、`street` | `a2ca1d6`（12-24 的 11×9） | 線上 4-1 是這版；12-25 的 13×9 重做沒做成模型 |

收進來時改過的兩處：
- `shops_3.py`、`shops_4.py` 的地圖改成直接讀 `docs/levels/data/`（`shop_zones.level_grid`），不再抄一份。
- `art/redesign/check_counters.py` 可以指定資料夾和關卡，地圖改讀 `docs/levels/data/`。

2027-01-02（問題 103）重建 1-3、1-4、1-6、2-3、2-5：`shops_redesign_*` 三支的地圖改成直接讀 `docs/levels/data/`，`art/redesign/maps/` 的複本不再使用。1-3 店外那盆花用腳本版本，之後重建比對相同。

## 4. 沒收的
| 東西 | 理由 |
|---|---|
| `shops_granny`（3-1～3-5，`antigravity/shop-3-all`） | 還在修、沒審、沒上線 |
| `art/redesign/build_shops.py`、`build_shared.py`、`build_foods.py`、拼圖和算圖腳本 | 工作單停用舊建法；算圖腳本寫死本機路徑 |
| `art/preview/`（`two_ways.py` 除外） | 讀合併版 `shops.glb`，線上已經分檔 |
| `build_shops.sh`、`build_late.sh`、`build_crew_0151.sh` | 直接寫進 `assets/glb/`，一跑就蓋掉線上模型 |
| 角色、公仔、廚房道具的腳本 | 不是店面工具，留在原分支 |

## 5. 資料夾裡的舊東西（不要抄）
- `shops_1_1.py`～`shops_1_4.py`、`shops_breakfast.py`：12-28 的舊版 1-x、2-1，已被 `shops_redesign_*` 取代。
- `shops_breakfast_v2.py` 的店面函式已被取代，但重做版還在用它的檯面函式。
- `shops_5.py` 是舊版 1-5、1-6；`shops_late.py` 仍列著它，跑整批時要用 `SHOPS=` 指定。

## 6. 指令
需要 Python 3 和 numpy。
```bash
python3 art/blender/compare_live.py
```
```bash
python3 art/blender/shops_redesign_alley.py
```
重做版（`shops_redesign_*`）寫到 `assets/glb/redesign/shops/`，不會碰線上檔。其他腳本預設寫到 `art/blender/out/`（git 忽略），但要先載入相容層或在 Blender 裡跑。

### 用 `bpy` 套件建兩區的店
4-x、5-x 原本是用 Blender 做的。沒有 Blender 程式時可以用 `bpy` 套件（Python 3.13）。2027-01-02 用它重建未修改的 4-5，壓縮後和線上檔逐位元組相同。
`shop_zones.py` 直接跑會在 fork 後卡住，要另外寫幾行，把它的 `multiprocessing.get_context` 換成照順序跑。

## 7. 還沒驗證
- 這台電腦沒有 Blender：陰影烘焙、輕量版剔面、`qa_shops.py`、`qa_zones.py` 都沒跑。
- 沒有用遊戲鏡頭看過重建出來的模型。
- `gltfpack` 壓縮沒跑。
- 只有 1-x、2-x 實際匯出過 GLB 並跑 `check_counters`（12 間都過，2-3 有兩個取餐窗格 `P` 列為沒檯面）；其他關只在記憶體裡建出幾何。
