// 模擬玩家玩一整關，算兩個廚師疊在一起（相距不到 0.6 格）的時間比例，看哪裡會卡住。
// 要放在有 src/ 和 tests/helpers/human.ts 的分支才能跑（mac/browser-test）：
//   複製到專案根目錄，再執行
//   node --experimental-transform-types --no-warnings crowd.ts 4-1,5-1 30
// 每行印 [關卡, 人數, 疊在一起的百分比, 最擠的四格]。3、4 人時每一對都算，所以可能超過 100%。
import { poseAt } from './src/shared/motion.ts';
import { LEVELS } from './src/shared/levels/index.ts';
import { playHuman } from './tests/helpers/human.ts';
const [ids, runs] = [process.argv[2]!.split(','), Number(process.argv[3])];
for (const id of ids) for (const cooks of [2, 3, 4]) {
  const level = LEVELS.find((l) => l.id === id)!;
  let t = 0, hit = 0; const at: Record<string, number> = {};
  for (let i = 0; i < runs; i++) playHuman(level, cooks, { profile: 'casual', seed: 1000 + i * 17, inspect: (g) => {
    const c = [...g.chefs.values()].map((x) => poseAt(x.m, g.tick));
    t++;
    for (let a = 0; a < c.length; a++) for (let b = a + 1; b < c.length; b++) {
      const k = 256;
      if (Math.hypot(c[a].x - c[b].x, c[a].y - c[b].y) / k < 0.6) { hit++; const q = `${Math.floor(c[a].x / k)},${Math.floor(c[a].y / k)}`; at[q] = (at[q] ?? 0) + 1; }
    }
  } });
  const top = Object.entries(at).sort((p, q) => q[1] - p[1]).slice(0, 4).map(([k, v]) => `(${k}) ${(100 * v / t).toFixed(1)}%`);
  console.log(JSON.stringify([id, cooks, +(100 * hit / t).toFixed(1), top]));
}
