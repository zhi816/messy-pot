/**
 * 用真的遊戲規則和測試機器人玩一局，挑幾個時刻存成樣張的資料，畫面才不是憑空編的。
 *   node --experimental-transform-types mockups/ui-v2/make-state.ts 1-4 4 30 3005
 * 關卡、人數、機器人猶豫多久、（可不寫）一定要放在第一個的 tick
 */
import { writeFileSync } from 'node:fs';
import type { Json } from '../../src/shared/entities.ts';
import { LEVELS } from '../../src/shared/levels/index.ts';
import type { ChefWire, OrderWire } from '../../src/shared/sim/types.ts';
import { play } from '../../tests/helpers/play.ts';

const [id = '1-4', crewText = '4', pauseText = '26', firstText] = process.argv.slice(2);
const level = LEVELS.find((l) => l.id === id)!;
const crew = Number(crewText);
const shots: { score: number; tick: number; entities: Record<string, Json> }[] = [];
const { summary } = play(level, crew, {
  pause: Number(pauseText),
  inspect: (g) => {
    const e = g.entities();
    const orders = Object.entries(e).filter(([k]) => k[0] === 'o').map(([, v]) => v as unknown as OrderWire);
    const left = orders.map((o) => (o.d === null ? 1 : (o.d - g.tick) / o.n));
    const chefs = Object.entries(e).filter(([k]) => k[0] === 'c').map(([, v]) => v as unknown as ChefWire);
    const moods = new Set(left.map((l) => (l > 0.5 ? 'g' : l > 0.25 ? 'y' : 'r')));
    const cells = new Set(chefs.map((c) => `${Math.round(c.x / 256)},${Math.round(c.y / 256)}`));
    const cooking = Object.values(e).filter((v) => (v as { cook?: unknown }).cook).length;
    const want = moods.size * 4 + Math.min(5, orders.length) * 2 + (orders.some((o) => o.ask) ? 2 : 0) +
      ('n' in e ? 2 : 0) + chefs.filter((c) => c.h).length + chefs.filter((c) => c.j).length * 1.5 + cooking + cells.size * 2 - chefs.filter((c) => c.w).length * 0.6;
    shots.push({ score: want, tick: g.tick, entities: JSON.parse(JSON.stringify(e)) });
  },
});
const best: typeof shots = shots.filter((s) => s.tick === Number(firstText));
for (const s of [...shots].sort((a, b) => b.score - a.score)) {
  if (best.every((b) => Math.abs(b.tick - s.tick) > 150)) best.push(s);
  if (best.length === 6) break;
}
writeFileSync(
  new URL(`./state/${id}-${crew}.json`, import.meta.url),
  JSON.stringify({ level: id, crew, shots: best, summary }),
);
console.log(best.map((b) => [b.tick, b.score.toFixed(1), Object.keys(b.entities).filter((k) => k[0] === 'o').length]), summary);
