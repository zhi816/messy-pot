# 重設計草稿資料夾

這裡是巷口小館＋早安早餐店第三版的 12 關 json 草稿：`1-1.json`～`1-6.json`、`2-1.json`～`2-6.json`。
這 12 份是正式草稿版面；美術可以直接修改這裡的版面欄位。
草稿不接進遊戲，也不放進 `docs/levels/data/`。

格式依架構文件 part3-architecture.md 第 3～5 節，欄位說明見 `tools/redesign/README.md`。

- `build_drafts.py` 預設保留這裡已有的版面欄位，只更新企劃參數；`--from-maps` 才從 `tools/redesign/inputs/maps-v3.json` 重新匯入版面。
- 巷口 1-2～1-6 另有 `fridge`（冷藏櫃 R：每台各自存量，開局 0，每種最多 3 份）與 `restock`（倉庫 U 只補飲料機 L：每台開局 3 杯、最多 6 杯，一箱補 3 杯），來自企劃參數 `alleyFridge`、`alleyRestock`。
- 星等門檻 `stars` 由 `tools/redesign/calibrate_stars.py` 寫入，不會是空值。

檢查與模擬：

```
python3 tools/redesign/run_all.py
```
