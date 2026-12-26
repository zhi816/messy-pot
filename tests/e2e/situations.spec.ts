import { expect, test } from '@playwright/test';
import { LOOK_ROWS } from '../../src/client/play/model/looks.ts';
import { Cook, closeAll, cut, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

test('斷線 15 秒：朋友照玩，回來坐原位；重新整理也回得來；房主離開換人當', async ({ browser }) => {
  const [a, b] = [await browser.newContext(), await browser.newContext()];
  const host = await Cook.open(a, '小宇', 0);
  const guest = await Cook.open(b, '阿明', 1);
  const code = await gather([host, guest], '1-2');
  await startLevel([host, guest]);
  const seat = guest.me;
  await Promise.all([host.cookUntil(() => host.taps > 8), guest.cookUntil(() => guest.taps > 8)]);

  const restore = await cut(b, guest.page);
  const served = () => host.events.filter((e) => e.e === 'serve').length;
  const before = served();
  const start = Date.now();
  await host.cookUntil(() => Date.now() - start > 15_000);
  await guest.shot('s1-offline');
  await host.shot('s1-friend');
  expect(host.room!.phase).toBe('playing');
  expect(host.room!.pause).toBeNull();
  expect(host.room!.seats[seat]!.on).toBe(false);
  await restore();
  const back = Date.now();
  await expect.poll(() => host.room!.seats[seat]!.on, { timeout: 15_000 }).toBe(true);
  console.log('回來花了', Date.now() - back, 'ms；斷線期間送出', served() - before);
  expect(guest.me).toBe(seat);
  const taps = guest.taps;
  await guest.cookUntil(() => guest.taps > taps + 3);

  await guest.page.reload();
  await expect.poll(() => host.room!.seats[seat]!.on).toBe(true);
  await guest.phase('playing');
  expect(guest.me).toBe(seat);
  await guest.cookUntil(() => guest.taps > taps + 6);

  await host.button('暫停').tap();
  await host.button('離開房間').tap();
  await host.shot('s1-leave');
  await host.button('離開').last().tap();
  await expect(host.button('開房間')).toBeVisible();
  await expect.poll(() => guest.room!.host).toBe(seat);
  // 暫停的人走了，剩下的人也能按繼續
  await guest.button('繼續').tap();
  await expect.poll(() => guest.room!.pause, { timeout: 10_000 }).toBeNull();
  await expect(guest.page).toHaveURL(new RegExp(`/r/${code}`));
});

test('一個人玩：暫停、切到別的分頁再回來、結束回選關', async ({ browser }) => {
  const context = await browser.newContext();
  const me = await Cook.open(context, '小宇', 2);
  await gather([me], '2-1');
  await startLevel([me]);
  await me.cookUntil(() => me.taps > 5);
  await me.button('暫停').tap();
  await expect.poll(() => me.room!.pause?.why).toBe('user');
  await me.shot('s2-paused');
  const tick = me.tick;
  await me.page.waitForTimeout(3000);
  expect(me.tick - tick).toBeLessThan(3);
  await me.button('繼續').tap();
  await expect.poll(() => me.room!.pause, { timeout: 10_000 }).toBeNull();
  await me.cookUntil(() => me.taps > 9);
  await me.button('暫停').tap();
  await me.button('回選關').tap();
  await me.button('回選關').last().tap();
  await me.phase('lobby');
});

test('登入 ID：新的先問、打錯可以取消、換手機輸入同一個 ID 接得回來', async ({ browser }) => {
  const id = `小宇${Date.now() % 100000}`;
  const first = await Cook.open(await browser.newContext(), '小宇');
  const { page } = first;
  await page.goto('/');
  await page.getByRole('button', { name: /取個 ID/ }).tap();
  await page.getByLabel('ID', { exact: true }).fill(id);
  await first.button('確定').tap();
  await expect(page.getByText('還沒有人用過，要建立新的嗎？')).toBeVisible();
  await first.shot('s3-new-id');
  await first.button('我打錯了').tap();
  await expect(page.getByLabel('ID', { exact: true })).toBeVisible();
  await page.getByLabel('ID', { exact: true }).fill(` ${id} `);
  await first.button('確定').tap();
  await first.button('建立').tap();
  await expect(page.getByRole('button', { name: new RegExp(id) })).toBeVisible();

  const second = await Cook.open(await browser.newContext(), '阿明');
  await second.page.goto('/');
  await second.page.getByRole('button', { name: /取個 ID/ }).tap();
  await second.page.getByLabel('ID', { exact: true }).fill(id);
  await second.button('確定').tap();
  await expect(second.page.getByText('這是你嗎？')).toBeVisible();
  await second.shot('s3-is-it-you');
  await second.page.getByRole('button', { name: '是我', exact: true }).tap();
  await expect(second.page.getByRole('button', { name: new RegExp(id) })).toBeVisible();
  await second.page.reload();
  await expect(second.page.getByRole('button', { name: new RegExp(id) })).toBeVisible();
  // 409 是伺服器在問「要建立嗎」「這是你嗎」，不是錯誤
  expect([...first.errors, ...second.errors].filter((e) => !e.includes('409'))).toEqual([]);
});

test('打錯房號、房間滿了，都說得清楚', async ({ browser }) => {
  const cooks: Cook[] = [];
  for (let i = 0; i < 4; i++) cooks.push(await Cook.open(await browser.newContext(), `玩家${i + 1}`, 4 + i));
  const code = await gather(cooks, '1-1');
  await cooks[0]!.page.waitForTimeout(1500);
  await cooks[0]!.shot('s4-four');
  const late = await Cook.open(await browser.newContext(), '晚到', 8);
  await late.page.goto('/');
  await late.page.getByLabel('房間代碼').fill(code.toLowerCase());
  await late.button('加入').tap();
  await expect(late.page.getByText('房間滿了，最多 4 個人')).toBeVisible();
  await late.shot('s4-full');
  await late.page.getByLabel('房間代碼').fill('2222');
  await late.button('加入').tap();
  await expect(late.page.getByText('找不到這個房間')).toBeVisible();
});

test('中途才來的朋友：先看大家煮和剩下的時間，下一關一起玩', async ({ browser }) => {
  const host = await Cook.open(await browser.newContext(), '小宇', 9);
  const code = await gather([host], '1-1');
  await startLevel([host]);
  const late = await Cook.open(await browser.newContext(), '阿明', 10);
  await late.page.goto(`/r/${code}`);
  await expect(late.page.getByText('先看他們煮，下一關一起玩')).toBeVisible({ timeout: 40_000 });
  // 第 1 關的時間等第一份送出去才開始走
  await host.cookUntil(() => host.events.some((e) => e.e === 'serve'));
  await expect(late.page.getByText(/這一關還有 \d:\d\d/)).toBeVisible();
  await late.shot('s6-late');
  await host.button('暫停').tap();
  await expect(late.page.getByText('朋友按了暫停')).toBeVisible();
  await host.button('回選關').tap();
  await host.button('回選關').last().tap();
  await late.phase('lobby');
  expect(late.room!.seats.find((s) => s.name === '阿明')?.wait).toBeFalsy();
  expect([...host.errors, ...late.errors]).toEqual([]);
});

test('手機直著拿：提示轉向，也可以直接橫著玩；轉過去之後點得準', async ({ browser }) => {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const me = await Cook.open(context, '小宇', 9);
  await me.page.goto('/');
  await expect(me.page.getByText('把手機轉成橫的')).toBeVisible();
  await me.shot('s5-portrait');
  await me.button('直接橫著玩').tap();
  await expect(me.button('開房間')).toBeVisible();
  await me.shot('s5-turned');
  await me.button('開房間').tap();
  await me.phase('lobby');
  await me.button(/^開始/).tap();
  await me.phase('playing', 40_000);
  me.turned = true;
  await me.cookUntil(() => me.events.some((e) => e.e === 'serve'));
  await me.shot('s5-turned-play');
});

test('各種手機尺寸的版面', async ({ browser }) => {
  const sizes = {
    se: [667, 375],
    'iphone-16': [852, 393],
    'pro-max': [932, 430],
    small: [640, 320],
    pad: [1024, 768],
  } as const;
  const me = await Cook.open(await browser.newContext(), '小宇', 10);
  const each = async (name: string) => {
    for (const [device, [width, height]] of Object.entries(sizes)) {
      await me.page.setViewportSize({ width, height });
      await me.page.waitForTimeout(500);
      await me.shot(`size-${device}-${name}`);
      // 沒有任何按鈕被切到畫面外
      const lost = await me.page.locator('button:visible').evaluateAll((all) =>
        all
          .filter((b) => !b.closest('.scroll'))
          .map((b) => ({ r: b.getBoundingClientRect(), text: b.getAttribute('aria-label') ?? b.textContent }))
          .filter(({ r }) => r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight)
          .map(({ text }) => text),
      );
      expect.soft(lost, `${device} ${name}`).toEqual([]);
    }
  };
  await me.page.goto('/');
  await each('home');
  await me.button('換造型').tap();
  await each('look');
  await me.button('好了').tap();
  await gather([me], '1-6');
  await each('lobby');
  await startLevel([me]);
  await me.cookUntil(() => me.taps > 6);
  await each('play');
});

test('每一種角色、表情、髮型、帽子、配件', async ({ browser }) => {
  const me = await Cook.open(await browser.newContext(), '小宇', 11);
  await me.page.goto('/');
  await me.button('換造型').tap();
  for (const key of ['face', 'hair', 'hat', 'extra', 'who'] as const) {
    const row = LOOK_ROWS.find((r) => r.key === key)!;
    const choices = me.page.getByRole('region', { name: row.title, exact: true }).getByRole('button');
    for (let i = 0; i < row.options.length; i++) {
      await choices.nth(i).tap();
      await me.page.waitForTimeout(250);
      await me.page.screenshot({
        path: `test-results/shots/look-${key}-${i}.png`,
        clip: { x: 0, y: 40, width: 270, height: 300 },
      });
    }
  }
  expect(me.errors).toEqual([]);
});

for (const net of ['good', '4g', 'bad', 'awful']) {
  test(`弱網路 ${net}：兩人玩完一關`, async ({ browser }) => {
    const i = { good: 18, '4g': 12, bad: 14, awful: 16 }[net]!;
    const cooks = [
      await Cook.open(await browser.newContext(), '小宇', i),
      await Cook.open(await browser.newContext(), '阿明', i + 1),
    ];
    const code = await gather(cooks, '1-1');
    // 阿明改用很差的網路重新進來
    cooks[1]!.room = null;
    await cooks[1]!.page.goto(`/r/${code}?net=${net}&debug=1`);
    await cooks[1]!.phase('lobby');
    // 房主那邊也看到他回來了才開始，不然這一局會照一個人算
    await expect.poll(() => cooks[0]!.room!.seats.every((s) => s.on)).toBe(true);
    await startLevel(cooks);
    expect(cooks[0]!.room!.crew).toBe(2);
    await Promise.all(cooks.map((c) => c.cookUntil()));
    const r = cooks[0]!.room!.result!;
    const taps = cooks.map((c) => c.taps).join('、');
    console.log(
      `${net} ${r.score}分 ${r.stars}★ 門檻${r.marks} 送出${r.served} 點擊${taps} ${JSON.stringify(r.stats)}`,
    );
    expect(r.stars).toBeGreaterThanOrEqual(1);
  });
}

test('同一個人開第二個分頁：新的接手，舊的說明原因；重新整理舊的可以拿回來', async ({ browser }) => {
  const [a, b] = [await browser.newContext(), await browser.newContext()];
  const host = await Cook.open(a, '小宇', 20);
  const guest = await Cook.open(b, '阿明', 21);
  const code = await gather([host, guest], '1-1');
  await startLevel([host, guest]);
  const seat = guest.me;

  const second = await Cook.open(b, '阿明', 21);
  // 新分頁連上就會踢掉舊分頁，提示 2.6 秒後會淡出；所以同時監聽提示與新分頁進場，再加驗不會消失的狀態
  await Promise.all([
    guest.page
      .getByText('你在另一個分頁或裝置進了這個房間')
      .waitFor({ state: 'visible' })
      .then(() => guest.shot('s8-replaced')),
    (async () => {
      await second.page.goto(`/r/${code}`);
      await second.phase('playing');
    })(),
  ]);
  expect(second.me).toBe(seat);
  expect(guest.serverErrors).toContain('replaced');
  await expect(guest.button('開房間')).toBeVisible();
  await second.cookUntil(() => second.taps > 3);
  expect(host.room!.seats.filter(Boolean)).toHaveLength(2);

  // 兩個分頁不會互搶：放著不動，座位一直在新的那個
  await second.page.waitForTimeout(5000);
  expect(host.room!.seats[seat]!.on).toBe(true);
  await Promise.all([
    second.page.getByText('你在另一個分頁或裝置進了這個房間').waitFor({ state: 'visible' }),
    (async () => {
      await guest.page.goto(`/r/${code}`);
      await guest.phase('playing');
    })(),
  ]);
  expect(second.serverErrors).toContain('replaced');
  await expect(second.button('開房間')).toBeVisible();
  const taps = guest.taps;
  await guest.cookUntil(() => guest.taps > taps + 3);
  expect([...host.errors, ...guest.errors, ...second.errors]).toEqual([]);
});

test('三人局兩人同時斷線且手上拿著東西：剩一人照玩、10 秒後物品放回檯面、兩人重連回原位', async ({
  browser,
}) => {
  const [ca, cb, cc] = [await browser.newContext(), await browser.newContext(), await browser.newContext()];
  const host = await Cook.open(ca, '小宇', 24);
  const g1 = await Cook.open(cb, '阿明', 25);
  const g2 = await Cook.open(cc, '小華', 26);
  await gather([host, g1, g2], '1-2');
  await startLevel([host, g1, g2]);
  const s1 = g1.me;
  const s2 = g2.me;

  const box1 = g1.stationOf('box')!;
  const box2 = g2.stationOf('box')!;
  const holding = (seat: number) =>
    Boolean((host.entity(`c${seat}`) as Record<string, unknown> | undefined)?.h);

  // 讓兩位客人都先走到箱子拿一份食材
  for (let i = 0; i < 12 && (!holding(s1) || !holding(s2)); i++) {
    if (!holding(s1)) await g1.tap(box1);
    if (!holding(s2)) await g2.tap(box2);
    await host.page.waitForTimeout(800);
  }
  expect(holding(s1)).toBe(true);
  expect(holding(s2)).toBe(true);

  const [restore1, restore2] = await Promise.all([cut(cb, g1.page), cut(cc, g2.page)]);
  // CDP 離線不會送出關閉訊框，伺服器要等 SERVER.silence.busy.off（10 秒）才判定離線，再過 10 秒才放下東西
  const waitOff = Date.now();
  await host.cookUntil(
    () =>
      (host.room!.seats[s1]!.on === false && host.room!.seats[s2]!.on === false) ||
      Date.now() - waitOff > 20_000,
  );
  expect(host.room!.seats[s1]!.on).toBe(false);
  expect(host.room!.seats[s2]!.on).toBe(false);
  const waitDrop = Date.now();
  await host.cookUntil(() => (!holding(s1) && !holding(s2)) || Date.now() - waitDrop > 15_000);
  expect(host.room!.phase).toBe('playing');
  expect(host.room!.pause).toBeNull();
  expect(holding(s1)).toBe(false);
  expect(holding(s2)).toBe(false);

  await Promise.all([restore1(), restore2()]);
  await expect
    .poll(() => host.room!.seats[s1]!.on && host.room!.seats[s2]!.on, { timeout: 15_000 })
    .toBe(true);
  expect(g1.me).toBe(s1);
  expect(g2.me).toBe(s2);
  const t1 = g1.taps;
  const t2 = g2.taps;
  await Promise.all([g1.cookUntil(() => g1.taps > t1 + 3), g2.cookUntil(() => g2.taps > t2 + 3)]);
  expect(host.errors).toEqual([]);
  // CDP 模擬離線期間 Chrome 會印出預期的 ERR_INTERNET_DISCONNECTED
  expect([...g1.errors, ...g2.errors].filter((e) => !e.includes('ERR_INTERNET_DISCONNECTED'))).toEqual([]);
});

test('混合房間：三人良好加一人很差，四人玩完一關', async ({ browser }) => {
  const nets = ['good', 'good', 'good', 'awful'] as const;
  const cooks: Cook[] = [];
  for (let i = 0; i < 4; i++) {
    cooks.push(await Cook.open(await browser.newContext(), `玩家${i + 1}`, 27 + i));
  }
  const code = await gather(cooks, '1-1');
  for (const [i, c] of cooks.entries()) {
    c.room = null;
    await c.page.goto(`/r/${code}?net=${nets[i]}&debug=1`);
    await c.phase('lobby');
  }
  await expect.poll(() => cooks[0]!.room!.seats.every((s) => s.on)).toBe(true);
  await startLevel(cooks);
  expect(cooks[0]!.room!.crew).toBe(4);
  await Promise.all(cooks.map((c) => c.cookUntil()));
  const r = cooks[0]!.room!.result!;
  console.log(
    `混合房間(3 good + 1 awful) ${r.score}分 ${r.stars}★ 送出${r.served} 點擊${cooks.map((c) => c.taps).join('、')}`,
  );
  expect(r.stars).toBeGreaterThanOrEqual(1);
  expect(r.served).toBeGreaterThan(0);
  for (const c of cooks) {
    expect(c.room!.result!.score).toBe(r.score);
    expect(c.room!.result!.stars).toBe(r.stars);
  }
  expect(cooks.flatMap((c) => c.errors)).toEqual([]);
});
