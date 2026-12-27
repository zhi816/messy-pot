// 用伺服器真的規則試算每一關的分數，給 stars.py 算星線。
// 要放在有 src/ 和 tests/helpers/human.ts 的分支才能跑（mac/browser-test）：
//   複製到專案根目錄，再執行
//   node --experimental-transform-types --no-warnings star-sim.ts 100 結果.json [1-3,1-4]
// 四個執行緒、18 關、每組 100 場，約三分鐘。
import { writeFileSync } from 'node:fs';
import { isMainThread, parentPort, Worker, workerData } from 'node:worker_threads';
import { LEVELS } from './src/shared/levels/index.ts';
import { playHuman } from './tests/helpers/human.ts';

type Job = [id: string, cooks: number, profile: 'novice' | 'casual' | 'skilled'];

if (isMainThread) {
  const [runs = '100', out = 'runs.json', only] = process.argv.slice(2);
  const jobs: Job[] = [];
  for (const level of LEVELS) {
    if (only && !only.split(',').includes(level.id)) continue;
    for (const cooks of [1, 2, 3, 4]) {
      for (const profile of ['novice', 'casual', 'skilled'] as const) jobs.push([level.id, cooks, profile]);
    }
  }
  const scores: Record<string, number[]> = {};
  let live = 4;
  for (let i = 0; i < 4; i++) {
    const worker = new Worker(new URL(import.meta.url), {
      workerData: Number(runs),
      execArgv: ['--experimental-transform-types', '--no-warnings'],
    });
    worker.on('error', (error) => {
      console.error(error);
      process.exit(1);
    });
    worker.on('message', (done: [string, number[]] | null) => {
      if (done) scores[done[0]] = done[1];
      const job = jobs.shift();
      if (job) return worker.postMessage(job);
      worker.terminate();
      if (--live === 0) writeFileSync(out, JSON.stringify(scores));
    });
  }
} else {
  parentPort!.on('message', ([id, cooks, profile]: Job) => {
    const level = LEVELS.find((l) => l.id === id)!;
    const scores = Array.from(
      { length: workerData as number },
      (_, i) => playHuman(level, cooks, { profile, seed: 1000 + i * 17 }).summary.score,
    );
    parentPort!.postMessage([`${id}|${cooks}|${profile}`, scores]);
  });
  parentPort!.postMessage(null);
}
