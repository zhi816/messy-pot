# 重設計草稿資料夾

這裡是巷口小館＋早安早餐店第三版的 12 關 json 草稿：`1-1.json`～`1-6.json`、`2-1.json`～`2-6.json`。
這 12 份是正式草稿版面；美術可以直接修改這裡的版面欄位。
草稿不接進遊戲，也不放進 `docs/levels/data/`。

格式依 `docs/design/alley-breakfast-redesign-spec.md`，欄位說明見 `tools/redesign/README.md`。

- `build_drafts.py` 預設保留這裡已有的版面欄位（含 `stock`）與 `stars`，只更新企劃參數；`--from-maps` 才從 `tools/redesign/inputs/maps-v3.json` 重新匯入版面。
- 巷口 1-2～1-6 另有 `stock`，依企劃參數 `alleyStock`，其中 `stock.pairs` 來自美術地圖：

  ```json
  {"start": 3, "cap": 3, "soloStart": 6, "soloCap": 6, "perBox": 3,
   "pairs": [{"station": [3, 3], "item": "cucumber-salad", "supply": [2, 4]}]}
  ```

  - 每筆 `pairs` 把一台冷藏櫃 `R` 或飲料機 `L`（`station`）和同樓的一台倉庫 `U`（`supply`）配成一對；每台 `R`、`L`、`U` 恰好出現一次。
  - 一台只放一種小菜或飲料。2 人以上開局 3 份、最多 3 份；單人開局 6 份、最多 6 份。玩家從配對的 `U` 搬一箱過去，補 3 份，不超過上限。
  - `R` 拿出來的小菜已裝盤：小黃瓜、皮蛋豆腐再到 `C` 切一下（毛豆已移除）。其他食材箱不限量。
  - 1-1 和全部早餐關沒有 `stock`，飲料機不限量。2-1～2-3 不可放 `R`、`U`。
- `seating.maxGroups`（依 1～4 人）、`feast`、出客間隔、耐心和上課鐘波次取自 `tools/redesign/inputs/planner-v3-params.json`。
- 2-3 另有 `curb.arcade` 騎樓範圍（2 格寬、至少 2 出口、只能從騎樓交機車餐）；2-5 另有 `bell.gate` 校門與 `bell.queue` 10 人排隊路徑（不擋補貨路線）；1-4～1-6 另有 `sim.eatSec: 25` 與 `fitTipBonus: 0.3`。
- 星等門檻 `stars` 由 `tools/redesign/calibrate_stars.py` 寫入，不會是空值。

檢查與模擬：

```
python3 tools/redesign/run_all.py
```

## 目前草稿的 stock.pairs

| 關 | 站點 | 品項 | 配對倉庫 |
|---|---|---|---|
| 1-2 | `R` [3, 3] | `cucumber-salad` | `U` [2, 4] |
| 1-2 | `L` [4, 3] | `winter-melon-tea` | `U` [2, 5] |
| 1-3 | `R` [2, 0] | `cucumber-salad` | `U` [1, 7] |
| 1-3 | `L` [9, 0] | `winter-melon-tea` | `U` [12, 4] |
| 1-4 | `R` [8, 0] | `cucumber-salad` | `U` [9, 7] |
| 1-4 | `L` [14, 0] | `winter-melon-tea` | `U` [13, 7] |
| 1-5 | `L` [10, 0] | `winter-melon-tea` | `U` [15, 5] |
| 1-5 | `R` [0, 8] | `cucumber-salad` | `U` [2, 13] |
| 1-5 | `R` [0, 10] | `century-egg-tofu` | `U` [4, 13] |
| 1-5 | `L` [15, 9] | `winter-melon-tea` | `U` [15, 13] |
| 1-6 | `L` [14, 0] | `winter-melon-tea` | `U` [15, 4] |
| 1-6 | `R` [1, 14] | `cucumber-salad` | `U` [8, 14] |
| 1-6 | `R` [3, 14] | `century-egg-tofu` | `U` [9, 14] |
| 1-6 | `L` [6, 14] | `winter-melon-tea` | `U` [10, 14] |
