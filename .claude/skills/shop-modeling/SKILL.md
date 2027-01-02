---
name: shop-modeling
description: 「一鍋亂」messy-pot 做一間店的固定步驟，從地圖到接進遊戲：用哪些共用零件和材質、尺寸和高度、牆不能擋人和穿插、檔案大小上限、建置、匯出、檢查和交件清單。要新做、重做或修改任何店面（art/blender/shops*.py、assets/glb/shops/）之前使用。Claude、Antigravity 都照這份做。
---

# 怎麼做一間店

> 摘要：蓋房子的方法大家用同一套（牆、窗、檯面、匯出、檢查），店長什麼樣子每間自己決定。顏色和造型不限制。先找現成零件，沒有才寫新的。

## 固定步驟
照順序做，細節在右欄。

| 步 | 做什麼 | 看哪裡 |
|---|---|---|
| 1 | 讀需求，寫下理解的需求 | 第 0 節 |
| 2 | 地圖：新關卡先做關卡資料並通過檢查；舊關卡直接讀現有的，不改 | [CODE_STYLE §3](../../../docs/tech/CODE_STYLE.md) 第 1～5 步；擺放限制看第 4 節 |
| 3 | 挑共用模型和零件 | 第 2 節 |
| 4 | 配材質和顏色 | 第 2.1 節 |
| 5 | 寫店面腳本，輸出到 `art/blender/out/` | 第 3、5、6.1 節 |
| 6 | 檢查 | 第 4、6.2、7 節 |
| 7 | 交件，宇看圖 | 第 8 節 |
| 8 | 宇看過才接進遊戲：壓縮進 `assets/`、登記、拍縮圖、跑測試 | 第 6.2、6.3 節；[CODE_STYLE §3](../../../docs/tech/CODE_STYLE.md) 第 6～12 步；第 8.1 節 |

## 0. 開工前
1. 讀需求：`git fetch`，再讀 `git show origin/claude/multi-ai-handoff:docs/REQUIREMENTS.md`。和本文不同時以需求為準。要寫 MD 時另外讀 `project-docs`。
2. 看已上線的店當標準：`assets/thumbs/` 裡的 4-2、5-6、1-5、2-3。比它們空、方、粗糙就還不能交。
3. 看 [art/blender/README.md](../../../art/blender/README.md)：哪個腳本做出線上的哪間店。
4. 用自己的話寫下理解的需求（10 行以內），再動手。

## 1. 共用的和要自己想的
| 共用（照下表，不要另寫一套） | 每間店自己決定（不套樣板） |
|---|---|
| 外框、牆、窗洞、檯面、地板畫法、匯出、檢查、尺寸 | 主角招牌、配色、牆面材質、窗形、燈、植物、地板花樣、外形、街景 |

宇 2026-12-28：「做的很統一」是缺點。拿另一間店換顏色不算交件。

## 2. 共用零件（每一種的標準做法）
`import shop_parts_5 as S` 就能用到 `shop_parts` 到 `shop_parts_5` 的零件；`shop_parts_6`（學校類）另外匯入。

| 要做什麼 | 標準做法 | 不要 |
|---|---|---|
| 房間外框、切角、弧牆 | `shopkit.outline`（`Line`／`Arc`）；掛牆上的東西用 `shopkit.hang` | 自己算牆面座標 |
| 牆 | `shop_base.Shop.wall(...)`；前面的矮牆加 `tall=LOW` | 用方塊疊牆 |
| 牆頂橫樑、門楣、矮牆上的玻璃、外側貼面、高起的地台 | `Shop.band`／`lintel`／`screen`／`clad`／`step` | |
| 窗 | 牆上開洞 `shopkit.Hole`，交給 `wall(holes=…)`；特別的窗型用 `redesign_kit_v2.win_*`（8 種） | 同一扇窗貼滿整間店 |
| 門 | 要會開的門：店面 JSON 寫 `door`，用 `doors.py` 現有的 `door_pizza`／`door_alley`／`door_bay`（新款也加在 `doors.py`） | 在店面裡另做一扇會開的門 |
| 檯面和櫃門 | `shops_breakfast_v2.curved_counter_with_rim` 加 `mount_doors`，連成一體、有圓角 | 一格一個分開的方塊 |
| 地板 | `redesign_kit_v2.floor_*_clean`（8 種）或 `shops_redesign_15_23.draw_*floor` | 分隔線、鑲邊、一格一色 |
| 招牌（主角） | 寫在自己的店面腳本；燈箱、掛布、黑板可用 `S.sign_box`、`S.menu_strips`、`S.noren`、`shop_parts_6.blackboard`／`sign_*` | 文字、把別店招牌換色 |
| 遮棚 | `S.awning(w, d, h, n, slots)` | |
| 燈 | `S.lamp_dome`／`lamp_woven`／`lantern`／`paper_lantern`／`sconce`／`street_lamp`，靠牆掛 | 房間中央的吊燈線、橫線 |
| 植物 | `S.pot_plant`／`planter`／`pot_row`／`tree`／`hedge` | 放在檯面上、一串綠球 |
| 架子、畫框、時鐘、雜貨 | `S.*`，寫之前先搜 `def ` 找有沒有 | 同樣的東西再寫一份 |
| 店外街景 | `shop_base.ground`／`slabs`／`paving`／`lawn` 加 `S.*` | 空地 |
| 桌椅、食材、鍋具、煎台、水槽、盤子 | **不做進店面**。遊戲依地圖放 `dining.py`、`shop_tables.py`、`tools.glb` 等共用模型 | 在店面裡畫一套 |
| 補貨箱、補貨檯、冷藏櫃、飲料機、食材箱 | **不做進店面**。程式畫的：`src/client/play/scene/fixtures.ts` | 在店面裡再疊一台（問題 81） |
| 匯出 | `shops_redesign_15_23.export_shop_bundle` | 複製舊檔的 `build_standalone` |
| 檢查 | 第 6 節的現成腳本 | 在店面腳本裡自己寫 `run_qa` |

### 2.1 材質和顏色
- 不用貼圖。每個零件指定一個色票名稱（slot，例如 `wall`、`wood`、`top`），顏色和光澤跟著名稱走。
- 名稱只能用 [shops.py](../../../art/blender/shops.py) 的 `PAL` 裡有的（`SLOTS`），用別的匯出會報錯。
- 場地共用色在同一檔的 `VENUES`，這間店自己的顏色放 `Shop` 的 `palette`（最後蓋上去的一層），照 `shops_redesign_alley.py` 的 `PAL_11` 寫法。
- 不改 `PAL`、`VENUES`、`GLOSS` 現有的值，也不加新 slot：會動到所有舊店。

**改共用零件會改到舊店的重建結果**。不要改現有函式的行為或參數，要新做法就加新函式。兩間店以上用得到的才放進共用檔，只有一間用的留在自己的腳本。

舊腳本裡的 `Shop.counter`、`build_standalone`、`run_qa`、`fbox`／`wbox` 只在修那些舊店時用，新店不要抄。

## 3. 尺寸和高度
| 項目 | 數字 |
|---|---|
| 一格 | 0.75 m；地板高度 0；正面朝鏡頭（glTF +Z） |
| 檯面高 | 0.52（遊戲把東西放在這個高度；檢查範圍 0.44～0.58） |
| `U`、`J` 台座 | 0.03～0.16 |
| 牆厚 | 0.16 |
| 後、左、右牆高 | 2.30（`shop_base.HIGH`） |
| 前面矮牆 | 0.34（`shop_base.LOW`） |
| 高過 0.60 的零件 | 匯出時自動進 `_walls`（只接收陰影） |
| 人佔的空間 | 走道格裡 0.02～1.12 高不能有東西；頭部（0.56～1.05）水平 0.36 m 內不能有東西 |
| 鏡頭 | 俯角 50°、垂直視角 30°（2-1 例外：55°、16°，[ADR-0064](../../../docs/decisions/0064-level-camera-2-1.md)）；手機 667×325、667×375、844×390、852×393、932×430 |

## 4. 牆和擺放：不能擋人、不能穿插
- 地圖只讀 `docs/levels/data/<關>.json`，不要在腳本裡抄一份（抄的那份會過期）。
- 牆是連續的薄牆圍一圈，立在工作台後面；左、右、後要看得到厚度和牆角。
- 客人站在店外時，那一段牆只留窗台高（0.26），臉和上半身要看得到（[問題 87](../../../docs/ISSUES.md#問題-87)，做法照 `shops_redesign_alley.py` 的 `SILL`、`BEAM`、`canopy`）。
- 看起來是檯面的格子一定能放東西（`=` 和工作站底下都要有檯面）；`#` 不能畫成檯面，做成牆、窗、高櫃、柱子。
- 走道、座位、出入口淨空；前景不擋人、工作台和泡泡。
- 東西之間不互相穿過（招牌、遮棚、燈、柱子）；街上的東西不穿進牆；不留破洞；不讓兩個面疊在同一個位置（會閃）。
- 主角招牌從手機鏡頭要完整看得到，不被上方時間牌擋住。
- 裝飾不能像可以拿的食材或垃圾桶。

## 5. 外觀底線
來源是需求和 1、2 主題工作單（`git show origin/claude/multi-ai-handoff:docs/tech/REDESIGN-WORK_ORDER.md` 第 3 節，含兩層樓樓梯的做法）。
- 「老店新開」：有台灣老元素，乾淨、可愛；不要老氣、不要太亮。
- 亮度：整張圖平均 165～180（0～255），比 225 亮的面積不超過 10%；晚上的店 140～165。
- 每面看得到的牆有自己的主題和材質變化（至少兩種），後牆不能連續 3 格空白。

## 6. 做法和指令
需要 Python 3 和 numpy。**不需要 Blender** 就能建置和匯出（`no_bpy_shim.py`）。

### 6.1 新店的骨架
另存成 `art/blender/shops_<主題>_<關>.py`，改 `ID`、外框和內容。下面只示範接法，不是樣板外觀。

```python
import json
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import no_bpy_shim

no_bpy_shim.install()

import numpy as np
import shopkit as K
import shops_breakfast_v2 as B2
import shops_redesign_15_23 as R
from dining import T
from shop_base import HIGH, LOW, Shop
from shopkit import Hole

ID = "1-1"  # 關卡編號
ROOT = Path(HERE).resolve().parents[1]
MAP = json.loads((ROOT / "docs" / "levels" / "data" / f"{ID}.json").read_text(encoding="utf-8"))["grid"]


def make():
    W, H = len(MAP[0]), len(MAP)
    pts = [(0, 0, 0), (W, 0, 0), (W, H, 0), (0, H, 0)]  # 外牆轉角（格），順時針；第三個數是圓角半徑
    s = Shop(ID, "alley-diner", MAP, pts, lambda x, z: np.full(np.shape(z), HIGH), None, {}, None)
    s.prims, who = K.outline([(*s.xy(x, z), r * T) for x, z, r in pts], closed=True)
    s.seg = {k: p for k, p in zip(who, s.prims)}
    back, right, front, left = (s.seg[(i, "line")] for i in range(4))
    wall = dict(low=("brick", 0.62), rail="wood", base="trim")
    s.wall(back, holes=[Hole(s.u(back, 1.5, 0), 1.05, 0.68, 1.56, 0.12, (2, 1), "trim")], **wall)
    s.wall(right, **wall)
    s.wall(left, **wall)
    s.wall(front, None, base=False, outer="brick", tall=LOW, coping="cap")  # 前面只做矮牆
    B2.curved_counter_with_rim(s, [(1, 0, 0.08), (6, 0, 0.08), (6, 1, 0.08), (1, 1, 0.08)], body="cab", top="top", rim="woodDark")
    R.draw_brick_floor(s, 0, 0, W, H, "pave", "paveB", "paveDeep", seed=11)
    s.floor = []
    return s


if __name__ == "__main__":
    out = Path(HERE) / "out"  # 被 git 忽略；不要直接寫進 assets/
    out.mkdir(exist_ok=True)
    R.export_shop_bundle(out / ID, ID, [make], is_zone=False)
```
骨架只放了一段檯面，照抄直接跑時 `check_counters` 會列出還缺的格子，補到通過為止。

兩個畫面的店：用 `shop_zones.Zone` 做兩個函式，`export_shop_bundle(..., [a, b], is_zone=True)`，照 `shops_redesign_15_23.shop_1_5_a`／`_b`。

### 6.2 建置、檢查、壓縮
```bash
python3 art/blender/shops_<主題>_<關>.py
```
```bash
python3 art/redesign/check_counters.py art/blender/out <關>
```
檢查每個檯面格都有檯面、走道沒被檯面蓋住。它只認 `=123456789CSGANWBDLM` 和 `U`、`J`，其他工作站（如 `F`、`K`、`O`、`Y`、`a-f`）要自己看。

`qa_shops.py`（走道、頭部、街景穿牆、從四種手機看有沒有擋人、破洞、閃爍）和 `qa_zones.py` 要用 Blender 的 `mathutils`。**沒有 Blender 就在交件時寫「qa_shops 沒跑」**，不要自己安裝。裡面的三角形上限 14500 是舊店的線，現在以檔案大小為準。

審圖通過後才壓縮進 `assets/`（同名檔案一蓋掉就換掉線上的店）：
```bash
npx -y gltfpack@1.3.0 -i art/blender/out/<關>.glb -o assets/glb/shops/<關>-lite.glb -cc -kn -ke -vp 16 -vn 10
```
```bash
cp art/blender/out/<關>.json assets/glb/shops/<關>.json
```

### 6.3 遊戲讀什麼
- 節點：`shop_<關>`、`_walls`、`_out`、`_glass`、`_shade`；兩個畫面是 `shop_<關>_a…`、`_b…`，JSON 另有 `zones`。
- JSON 的 `map` 要和關卡 `grid` 一字不差，否則遊戲不用這間店。
- `export_shop_bundle` 不寫 `door`、`floor`；要會開的門得另外補進 JSON。

## 7. 檔案大小
- 每間 `<關>-lite.glb` gzip 後 ≤ 250 KB；所有店面合計 ≤ 3 MB（[ADR-0062](../../../docs/decisions/0062-shop-glb-size-budget.md)，`npm run check` 會擋）。
- 超過先減小圓角分段、看不到的面和重複小物，不要自己改上限。

## 8. 交件清單
- [ ] 店面腳本（能從乾淨的分支重建出交出來的模型）
- [ ] 用到的指令和輸出；`check_counters` 結果
- [ ] 哪些檢查沒跑（特別是 `qa_shops`）
- [ ] 每間三角形數、`-lite.glb` 的大小
- [ ] 667×325 和 667×375 的圖：空店、擺好東西各一，並和已上線的店並排
- [ ] 自己先放大看過：擋人、穿插、破洞、招牌被蓋
- [ ] [ASSET_REGISTER.md](../../../docs/art/ASSET_REGISTER.md) 登記

接進遊戲是另一步，宇看過圖才做，改哪裡看 [CODE_STYLE.md](../../../docs/tech/CODE_STYLE.md) 第 3 節。

### 8.1 接進遊戲後的檢查
- `tests/unit/play/shop-walls.test.ts`：牆不擋角色和工作檯、不穿牆。新店要把關卡加進它的 `IDS`。
- `tests/unit/play/guest-view.test.ts`：店外站位的客人看得到。有站位的店自動納入。
- `npm run check:level -- <關卡>`；改到共用程式會自動改跑合併階段（[REGRESSION](../../../docs/REGRESSION.md)「各階段跑什麼」）。

## 9. 不能做的
- 只改線上 GLB 或 JSON、不改腳本（下次重建就退回去）。
- 模型有問題在遊戲程式裡寫單關修補。回頭改腳本、重新匯出。
- 重做或覆蓋別人的現有 GLB（沒有被指派時）。
- 沒跑的檢查寫成通過。
