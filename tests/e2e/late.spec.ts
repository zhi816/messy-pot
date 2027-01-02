import { expect, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { Cook, closeAll, cut, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

const filterOfflineErrors = (errors: string[]) =>
  errors.filter((e) => !e.includes('ERR_INTERNET_DISCONNECTED'));

/** 比較兩邊玩家是否看到同一份分數、訂單進度與客人清單 */
function sameState(a: Cook, b: Cook) {
  return {
    score: a.score() === b.score(),
    orders: JSON.stringify(a.orderList()) === JSON.stringify(b.orderList()),
    guests: JSON.stringify(a.guestSummary()) === JSON.stringify(b.guestSummary()),
  };
}

test('W31-1：3-6 校慶午餐，一批 ×4 做到一半有人斷線再回來', async ({ browser }) => {
  test.setTimeout(240_000);
  // RULES.batch(crew) 只有 4 人局才會出完整的 ×4 一批相同訂單
  const contexts = [
    await browser.newContext(),
    await browser.newContext(),
    await browser.newContext(),
    await browser.newContext(),
  ];
  const cooks = [
    await Cook.open(contexts[0]!, '小宇', 0),
    await Cook.open(contexts[1]!, '阿明', 1),
    await Cook.open(contexts[2]!, '小華', 2),
    await Cook.open(contexts[3]!, '阿美', 3),
  ];
  const [host, guest, ...others] = cooks as [Cook, Cook, Cook, Cook];
  await gather(cooks, '3-6');
  await startLevel(cooks);
  const seat = guest.me;

  // 等到場上出現 ×4 批次訂單且已經送出 1–3 份（做到一半）
  const activeBatch = () => host.orderList().find((o) => o.r.length === 4 && o.got > 0 && o.got < 0b1111);
  const batchDeadline = Date.now() + 120_000;
  await Promise.all(
    cooks.map((c) => c.cookUntil(() => Boolean(activeBatch()) || Date.now() > batchDeadline)),
  );
  const batchBefore = activeBatch();
  expect(
    batchBefore,
    `應在 120 秒內看到 3-6 的 ×4 批次做到一半（目前 score=${host.score()} orders=${JSON.stringify(host.orderList())}）`,
  ).toBeDefined();

  // 斷線 12 秒，另外三人繼續做菜
  const restore = await cut(contexts[1]!, guest.page);
  const offStart = Date.now();
  await Promise.all([host, ...others].map((c) => c.cookUntil(() => Date.now() - offStart > 12_000)));
  expect(host.room!.phase).toBe('playing');
  expect(host.room!.pause).toBeNull();
  expect(host.room!.seats[seat]!.on).toBe(false);

  // 接回網路並等待四人狀態完全一致
  await restore();
  await expect.poll(() => host.room!.seats[seat]!.on, { timeout: 20_000 }).toBe(true);
  await expect
    .poll(() => sameState(host, guest), { timeout: 15_000 })
    .toEqual({ score: true, orders: true, guests: true });
  for (const c of others) {
    await expect
      .poll(() => sameState(host, c), { timeout: 15_000 })
      .toEqual({ score: true, orders: true, guests: true });
  }

  // 四人都能繼續操作不會卡住
  const beforeTaps = cooks.map((c) => c.taps);
  await Promise.all(cooks.map((c, i) => c.cookUntil(() => c.taps >= beforeTaps[i]! + 4)));
  console.log(
    `[W31-1 3-6] 4P batch=${batchBefore!.key}(got=${batchBefore!.got}) score=${host.score()} orders=${host.orderList().length} taps=${cooks.map((c) => c.taps).join(',')}`,
  );
  for (const c of [host, ...others]) expect(c.errors).toEqual([]);
  expect(filterOfflineErrors(guest.errors)).toEqual([]);
});

test('W31-2：4-6 商場美食廣場，整桌客人預告期間斷線、進門時回來', async ({ browser }) => {
  test.setTimeout(240_000);
  const [ca, cb] = [await browser.newContext(), await browser.newContext()];
  const host = await Cook.open(ca, '小宇', 2);
  const guest = await Cook.open(cb, '阿明', 3);
  await gather([host, guest], '4-6');
  await startLevel([host, guest]);
  const seat = guest.me;

  // 等到整桌客人預告 t0 出現且還沒開門（in === 0）
  const warnDeadline = Date.now() + 100_000;
  await Promise.all([
    host.cookUntil(() => {
      const p = host.partyWire('t0');
      return Boolean(p && p.in === 0) || Date.now() > warnDeadline;
    }),
    guest.cookUntil(() => {
      const p = host.partyWire('t0');
      return Boolean(p && p.in === 0) || Date.now() > warnDeadline;
    }),
  ]);
  const warn = host.partyWire('t0');
  expect(warn, '應看到 4-6 的整桌客人預告 t0').toBeDefined();
  expect(warn!.in).toBe(0);

  // 預告期間讓 guest 斷線，等到第一位整桌客人開始走進門再接回來
  const restore = await cut(cb, guest.page);
  const enterDeadline = Date.now() + 75_000;
  await host.cookUntil(() => {
    const p = host.partyWire('t0');
    const walkingParty = host.orderList().some((o) => o.party === 0);
    return Boolean((p && p.in > 0) || walkingParty || Date.now() > enterDeadline);
  });
  const entered = host.partyWire('t0');
  const sawPartyEnter = Boolean((entered && entered.in > 0) || host.orderList().some((o) => o.party === 0));
  expect(sawPartyEnter, '整桌客人應在期限內開始進門').toBe(true);
  expect(host.room!.phase).toBe('playing');
  expect(host.room!.seats[seat]!.on).toBe(false);

  // 接回網路並確認兩邊分數、訂單與客人（含走進門中 w*）完全一致
  await restore();
  await expect.poll(() => host.room!.seats[seat]!.on, { timeout: 20_000 }).toBe(true);
  await expect
    .poll(() => sameState(host, guest), { timeout: 15_000 })
    .toEqual({ score: true, orders: true, guests: true });

  // 接回後兩邊繼續做菜確認不卡住
  const hTaps = host.taps;
  const gTaps = guest.taps;
  await Promise.all([
    host.cookUntil(() => host.taps >= hTaps + 4),
    guest.cookUntil(() => guest.taps >= gTaps + 4),
  ]);
  const g = host.guestSummary();
  console.log(
    `[W31-2 4-6] partyIn=${entered?.in ?? 'done'} score=${host.score()} orders=${g.orders.length} walks=${g.walks.length} eating=${g.eatingSeats.length}`,
  );
  expect(host.errors).toEqual([]);
  expect(filterOfflineErrors(guest.errors)).toEqual([]);
});

test('W31-3：5-6 渡輪大餐，半場換菜時網路很差並短暫斷線，回來後餐檯存量一致', async ({ browser }) => {
  test.setTimeout(360_000);
  const [ca, cb] = [await browser.newContext(), await browser.newContext()];
  const host = await Cook.open(ca, '小宇', 4);
  const guest = await Cook.open(cb, '阿明', 5);
  const code = await gather([host, guest], '5-6');
  guest.room = null;
  await guest.page.goto(`/r/${code}?net=awful&debug=1`);
  await guest.phase('lobby');
  await expect.poll(() => host.room!.seats.every((s) => s.on)).toBe(true);
  await startLevel([host, guest]);
  const seat = guest.me;
  const halfTick = (levelById('5-6')!.change!.atSec - 6) * 20;

  // 一邊玩到接近半場換菜（換菜前 6 秒），多給 26 秒的餘裕
  const preHalfDeadline = Date.now() + (halfTick / 20 + 26) * 1000;
  await Promise.all([
    host.cookUntil(() => host.tick >= halfTick || Date.now() > preHalfDeadline),
    guest.cookUntil(() => host.tick >= halfTick || Date.now() > preHalfDeadline),
  ]);
  expect(host.tick, '應進入 5-6 半場換菜前 6 秒').toBeGreaterThanOrEqual(halfTick);

  // 半場換菜前短暫斷線，等 half 事件發生後再過幾秒接回來
  const restore = await cut(cb, guest.page);
  const halfDeadline = Date.now() + 40_000;
  await host.cookUntil(() => host.events.some((e) => e.e === 'half') || Date.now() > halfDeadline);
  expect(
    host.events.some((e) => e.e === 'half'),
    '應觸發 5-6 半場換菜事件',
  ).toBe(true);
  const postHalf = Date.now();
  await host.cookUntil(() => Date.now() - postHalf > 4_000);

  await restore();
  await expect.poll(() => host.room!.seats[seat]!.on, { timeout: 25_000 }).toBe(true);

  // 接回後兩邊繼續煮菜，在同一次 expect.poll 內等到至少一個餐檯有存量且兩邊完全一致（不重讀避免競態）
  let syncedStocks: ReturnType<Cook['buffetStocks']> = [];
  let stopCooking = false;
  const cookingAfter = Promise.all([host.cookUntil(() => stopCooking), guest.cookUntil(() => stopCooking)]);
  try {
    await expect
      .poll(
        () => {
          const hs = host.buffetStocks();
          const gs = guest.buffetStocks();
          const state = sameState(host, guest);
          const ok =
            hs.length === 4 &&
            hs.some((s) => s.stock > 0) &&
            hs.some((s) => s.dish === 'fried-shrimp' || s.next === 'fried-shrimp') &&
            JSON.stringify(hs) === JSON.stringify(gs) &&
            state.score &&
            state.orders &&
            state.guests;
          if (ok) {
            syncedStocks = hs;
            stopCooking = true;
          }
          return {
            hasFour: hs.length === 4,
            hasStock: hs.some((s) => s.stock > 0),
            swapped: hs.some((s) => s.dish === 'fried-shrimp' || s.next === 'fried-shrimp'),
            buffets: JSON.stringify(hs) === JSON.stringify(gs),
            ...state,
          };
        },
        { timeout: 90_000, intervals: [100, 150, 200] },
      )
      .toEqual({
        hasFour: true,
        hasStock: true,
        swapped: true,
        buffets: true,
        score: true,
        orders: true,
        guests: true,
      });
  } finally {
    stopCooking = true;
    await cookingAfter.catch(() => undefined);
    if (syncedStocks.length === 0) syncedStocks = host.buffetStocks();
  }

  const hTaps = host.taps;
  const gTaps = guest.taps;
  await Promise.all([
    host.cookUntil(() => host.taps >= hTaps + 4),
    guest.cookUntil(() => guest.taps >= gTaps + 4),
  ]);
  console.log(
    `[W31-3 5-6] score=${host.score()} buffets=${JSON.stringify(syncedStocks.map((s) => `${s.dish}:${s.stock}/${s.cap}${s.next ? `->${s.next}` : ''}`))}`,
  );
  expect(host.errors).toEqual([]);
  expect(filterOfflineErrors(guest.errors)).toEqual([]);
});

test('W31-4：雙畫面兩人在不同區，其中一人重新整理回到原本那一區', async ({ browser }) => {
  test.setTimeout(150_000);
  const [ca, cb] = [await browser.newContext(), await browser.newContext()];
  const host = await Cook.open(ca, '小宇', 6);
  const guest = await Cook.open(cb, '阿明', 7);
  await gather([host, guest], '4-6');
  await startLevel([host, guest]);
  const seat = guest.me;

  // 讓 host 留在 0 區（中庭），guest 走到 1 區（廚房）
  for (let i = 0; i < 20 && (host.screenIndex() !== 0 || guest.screenIndex() !== 1); i++) {
    if (host.screenIndex() !== 0) await host.walkToZone(0);
    if (guest.screenIndex() !== 1) await guest.walkToZone(1);
    await host.page.waitForTimeout(700);
  }
  expect(host.screenIndex(), 'host 應在 0 區（中庭）').toBe(0);
  expect(guest.screenIndex(), 'guest 應在 1 區（廚房）').toBe(1);
  const beforeZone = guest.screenIndex();

  // 重新整理 guest 頁面，確認回來還在原本那一區且兩邊分數／客人一致
  await guest.page.reload();
  await expect.poll(() => host.room!.seats[seat]!.on, { timeout: 20_000 }).toBe(true);
  await guest.phase('playing', 25_000);
  expect(guest.me).toBe(seat);
  await expect.poll(() => guest.entity(`c${seat}`), { timeout: 10_000 }).toBeDefined();
  const afterZone = guest.screenIndex();
  expect(afterZone, '重新整理後應回到原本那一區').toBe(beforeZone);
  expect(host.screenIndex()).toBe(0);
  await expect
    .poll(() => sameState(host, guest), { timeout: 15_000 })
    .toEqual({ score: true, orders: true, guests: true });

  const hTaps = host.taps;
  const gTaps = guest.taps;
  await Promise.all([
    host.cookUntil(() => host.taps >= hTaps + 3),
    guest.cookUntil(() => guest.taps >= gTaps + 3),
  ]);
  console.log(
    `[W31-4 4-6] hostZone=${host.screenIndex()} guestZoneBefore=${beforeZone} guestZoneAfter=${afterZone} score=${host.score()}`,
  );
  expect(host.errors).toEqual([]);
  expect(guest.errors).toEqual([]);
});
