import { describe, expect, it } from 'vitest';
import { ServerClock, TickClock } from '../../../src/client/net/clock.ts';
import { seeded } from '../../../src/client/net/netsim.ts';

const TRUE = 5_000_000;

describe('ServerClock', () => {
  it('對稱抖動下，誤差遠小於 RTT 的一半', () => {
    for (const [delay, jitter, bound] of [
      [15, 2.5, 3],
      [50, 15, 12],
      [150, 50, 40],
      [300, 100, 80],
    ] as const) {
      for (let seed = 1; seed <= 20; seed++) {
        const random = seeded(seed);
        const clock = new ServerClock();
        for (let i = 0; i < 8; i++) {
          const sent = i * 2000;
          const up = delay + (random() * 2 - 1) * jitter;
          const down = delay + (random() * 2 - 1) * jitter;
          clock.sample(sent, sent + up + down, TRUE + sent + up, true);
        }
        expect(Math.abs(clock.serverNow(20_000) - TRUE - 20_000)).toBeLessThan(bound);
      }
    }
  });

  it('修正是慢慢靠過去：時間永遠往前，快慢不超過一成', () => {
    const clock = new ServerClock();
    clock.sample(0, 400, TRUE + 390, true); // 只有下行很快：估計偏了 190 ms
    let last = clock.serverNow(400);
    clock.sample(1000, 1020, TRUE + 1010, false);
    for (let t = 416; t < 6000; t += 16) {
      const now = clock.serverNow(t);
      if (t > 1020) {
        expect(now - last).toBeGreaterThanOrEqual(16 * 0.899);
        expect(now - last).toBeLessThanOrEqual(16 * 1.101);
      }
      last = now;
    }
    expect(Math.abs(clock.serverNow(6000) - TRUE - 6000)).toBeLessThan(15);
  });

  it('本機時鐘在休眠時停住：第一個新樣本就對準，不被舊的低 RTT 樣本拖住', () => {
    const clock = new ServerClock();
    for (let i = 0; i < 5; i++) clock.sample(i * 2000, i * 2000 + 10, TRUE + i * 2000 + 5, false);
    const asleep = 60_000; // 真實過了一分鐘，本機只覺得過了 100 ms
    const jumped = clock.sample(8110, 8410, TRUE + 8260 + asleep, false);
    expect(jumped).toBe(true);
    expect(clock.serverNow(8410)).toBeCloseTo(TRUE + 8410 + asleep, 0);
  });
});

describe('TickClock', () => {
  it('進行中只前進；暫停停在指定的 tick；繼續後接著走', () => {
    const ticks = new TickClock();
    expect(ticks.at(123)).toBe(0);
    expect(ticks.set({ k: 0, at: 1000, run: true }, 1000)).toBe(true);
    expect(ticks.at(2000)).toBe(20);
    expect(ticks.at(1900)).toBe(20); // 時間往回修一點點：等它追上
    expect(ticks.at(500)).toBe(20);
    expect(ticks.set({ k: 18, at: 2050, run: false }, 2050)).toBe(true);
    expect(ticks.at(9000)).toBe(18);
    ticks.set({ k: 18, at: 10_000, run: true }, 10_000);
    expect(ticks.at(10_100)).toBe(20);
  });

  it('伺服器小幅重新對時不倒退；從較早的存檔接著跑就照它的', () => {
    const ticks = new TickClock();
    ticks.set({ k: 0, at: 0, run: true }, 0);
    expect(ticks.at(5000)).toBe(100);
    expect(ticks.set({ k: 97, at: 5000, run: true }, 5000)).toBe(false);
    expect(ticks.at(5000)).toBe(100);
    expect(ticks.at(5250)).toBe(102);
    expect(ticks.set({ k: 40, at: 5250, run: true }, 5250)).toBe(true);
    expect(ticks.at(5250)).toBe(40);
  });
});
