# 新關卡怎麼加

> 摘要：複製一份現有的關卡 JSON 改地圖，跑檢查和模擬，再把設計意圖寫進 [README.md](README.md) 的表格。

1. 複製 `data/` 裡最像的一關，改 `id`、`venue`、`index`、`name`、`grid`、`crates`、`spawns`、`orderCycle`
2. 刪掉 `starTune`、`generated`、`loadAdjust`
3. 新食材、新食譜、新工作站先寫進 `data/catalog.json`
4. `python3 -I docs/levels/tools/levels.py tune 400 <id>`，再跑 `check` 和 `sim 400 <id>`
5. 對照下面的清單，試玩後把真人分數記在 devlog

## 開做前要答得出來
- [ ] 這關新增哪一件事？只能一件
- [ ] 2 人、4 人各自怎麼分工？有沒有人會沒事做？
- [ ] 單人走不走得完？
- [ ] 換掉裝潢之後，它和別的場地同一關還是不一樣嗎？

## 模擬結果的標準（2 到 4 人）
- [ ] 新手團 1★ ≥ 94%，2★ ≥ 50%（第 5、6 關 ≥ 30%）。做不到就列進 [BENCHMARK §4.4](../design/BENCHMARK.md) 的「真人試玩優先檢查」
- [ ] 第一次玩 3★ 介於 10% 和 40%
- [ ] 練過的團 3★ ≥ 60%
- [ ] 亂玩 3★ ≤ 3%
- [ ] 第一次玩的人平均閒置 ≤ 25%
