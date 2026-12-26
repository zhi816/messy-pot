# 客人進場時間表（草案）

> 摘要：試排「開工後備料、後半場一波一波來」的時間表，用真的遊戲規則加真人模擬器算星數。**遊戲數值和規則都沒改**，等審查同意。

```bash
for l in 4-1 4-2 4-3; do RUNS=200 OUT=/tmp/arrivals npx vitest run --config tools/arrivals/vitest.config.ts $l.run & done; wait
```

- `schedules.ts`：時間表本身。要改秒數改這裡
- `sim.ts`：模擬兩條還沒放進遊戲的規則（備料時間不算關卡時間；波次照固定時間到，空檔另外補零散客人）
- `OUT` 要先建好資料夾；不屬於 `npm run check`
