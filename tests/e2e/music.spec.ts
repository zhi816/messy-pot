import { mkdirSync } from 'node:fs';
import { expect, type Locator, type Page, test } from '@playwright/test';
import { LEVELS } from '../../src/shared/levels/index.ts';
import { isSoon } from '../../src/shared/levels/release.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

/**
 * 背景音樂在真的瀏覽器裡：開放的每一關放對的曲子、暫停和切到背景會停、回大廳換歌。
 * 同一份也拍音樂開關的畫面給人審：`MUSIC_SHOTS=1 npx playwright test tests/e2e/music.spec.ts -g 畫面`
 * 圖在 test-results/shots/music/，每張上面標了是哪一頁。
 */
test.afterEach(closeAll);

interface Loop {
  seconds: number;
  on: boolean;
}

/** 記下每一條「從 0.25 秒開始循環」的聲音，也就是音樂；環境聲沒有設循環起點 */
const listen = (page: Page) =>
  page.addInitScript(() => {
    const loops: Loop[] = [];
    const contexts: AudioContext[] = [];
    Object.assign(window, { loops, contexts });
    const { start, stop } = AudioBufferSourceNode.prototype;
    const mine = new WeakMap<AudioScheduledSourceNode, Loop>();
    AudioBufferSourceNode.prototype.start = function (this: AudioBufferSourceNode, ...at: [number?]) {
      if (this.loop && this.loopStart > 0) {
        const loop = { seconds: this.loopEnd - this.loopStart, on: true };
        loops.push(loop);
        mine.set(this, loop);
        contexts.push(this.context as AudioContext);
      }
      start.apply(this, at);
    };
    AudioBufferSourceNode.prototype.stop = function (this: AudioBufferSourceNode, at?: number) {
      const loop = mine.get(this);
      if (loop) loop.on = false;
      stop.call(this, at);
    };
  });

const playing = (page: Page) =>
  page.evaluate(() =>
    (window as unknown as { loops: Loop[] }).loops.filter((l) => l.on).map((l) => l.seconds.toFixed(3)),
  );

/** 一圈幾秒，用來認是哪一首；和 src/client/audio/tracks.ts 的 loop 一樣 */
const SECONDS: Readonly<Record<string, string>> = {
  lobby: '68.571',
  'corner-pizza': '56.471',
  'bay-buffet': '54.340',
  'alley-diner': '61.277',
  'breakfast-shop': '46.452',
};

for (const [i, level] of LEVELS.filter((l) => !isSoon(l.id)).entries()) {
  test(`音樂 ${level.id}：進店換歌、暫停和切到背景會停、回大廳換回來`, async ({ browser }) => {
    const me = await Cook.open(await browser.newContext(), '小宇', i);
    const { page } = me;
    await listen(page);
    await gather([me], level.id);
    // 預設開著：碰過畫面之後大廳的曲子就在放
    await expect.poll(() => playing(page)).toEqual([SECONDS.lobby]);
    await me.button('關掉音樂').tap();
    await expect.poll(() => playing(page)).toEqual([]);
    await me.button('打開音樂').tap();
    await expect.poll(() => playing(page)).toEqual([SECONDS.lobby]);

    await startLevel([me]);
    const shop = [SECONDS[level.venue]];
    await expect.poll(() => playing(page)).toEqual(shop);
    await me.button('暫停').tap();
    await expect.poll(() => playing(page)).toEqual([]);
    // 在暫停畫面關掉再打開，馬上聽得到
    await me.button('關掉音樂').tap();
    await me.button('打開音樂').tap();
    await expect.poll(() => playing(page)).toEqual(shop);
    await me.button('繼續').tap();
    await expect.poll(() => me.room!.pause ?? null, { timeout: 20_000 }).toBeNull();
    expect(await playing(page)).toEqual(shop);

    const tab = (state: string) =>
      page.evaluate((visibilityState) => {
        Object.defineProperty(document, 'visibilityState', { configurable: true, value: visibilityState });
        document.dispatchEvent(new Event('visibilitychange'));
      }, state);
    const device = () =>
      page.evaluate(() => (window as unknown as { contexts: AudioContext[] }).contexts.at(-1)!.state);
    await tab('hidden');
    await expect.poll(device).toBe('suspended');
    await tab('visible');
    await expect.poll(device).toBe('running');

    await me.button('暫停').tap();
    // 再按一次是確認
    await me.button('回選關').tap();
    await expect(me.page.getByText('結束這一關，回去選關？')).toBeVisible();
    await me.button('回選關').tap();
    await me.phase('lobby');
    await expect.poll(() => playing(page)).toEqual([SECONDS.lobby]);
    expect(me.errors).toEqual([]);
  });
}

test('音樂預設開著：碰畫面之前不下載；舊存檔打開一次；關掉之後重開還是關的', async ({ page }) => {
  const files: string[] = [];
  const errors: string[] = [];
  page.on('request', (r) => {
    if (r.url().includes('.m4a')) files.push(r.url());
  });
  page.on('pageerror', (e) => errors.push(e.message));
  await listen(page);
  const stored = () => page.evaluate(() => JSON.parse(localStorage.getItem('messy-pot/audio') ?? 'null'));
  const open = async () => {
    files.length = 0;
    await page.goto('/');
    await expect(page.locator('.boot')).toHaveCount(0);
    await expect(page.getByRole('button', { name: /音樂$/ })).toBeVisible();
  };

  await open();
  await page.waitForTimeout(1000);
  expect(files).toEqual([]);
  expect(await playing(page)).toEqual([]);
  await page.mouse.click(4, 4);
  await expect.poll(() => playing(page)).toEqual([SECONDS.lobby]);

  await page.evaluate(() => localStorage.setItem('messy-pot/audio', '{"music":0,"sfx":0.35}'));
  await open();
  expect(await stored()).toEqual({ music: 0.45, sfx: 0.35, v: 2 });
  await page.getByRole('button', { name: '關掉音樂' }).click();
  await open();
  await page.mouse.click(4, 4);
  await page.waitForTimeout(1500);
  expect(files).toEqual([]);
  expect(await playing(page)).toEqual([]);
  expect(await stored()).toEqual({ music: 0, sfx: 0.35, v: 2 });
  expect(errors).toEqual([]);
});

/** 手指點得到的範圍 */
const reachable = async (...buttons: Locator[]) => {
  for (const b of buttons) {
    const box = (await b.boundingBox())!;
    const name = (await b.getAttribute('aria-label')) ?? '';
    expect(Math.min(box.width, box.height), name).toBeGreaterThanOrEqual(44);
  }
};

test.describe('畫面', () => {
  test.skip(!process.env.MUSIC_SHOTS, '只有要拍給人看的時候才跑');

  for (const [width, height] of [
    [667, 325],
    [844, 390],
  ] as const) {
    test(`音樂開關 ${width}x${height}`, async ({ browser }) => {
      const context = await browser.newContext({ viewport: { width, height } });
      const me = await Cook.open(context, '小宇', 9);
      const paper = await context.newPage();
      await paper.setViewportSize({ width, height: height + 30 });
      const dir = 'test-results/shots/music';
      mkdirSync(dir, { recursive: true });

      /** 等看得到的小圖都拍好，再拍畫面；上面加一條寫這是哪一頁 */
      const shot = async (name: string) => {
        await expect(me.page.locator('.boot')).toHaveCount(0);
        await expect
          .poll(
            () =>
              me.page.evaluate(
                () =>
                  [...document.querySelectorAll('.pic')].filter((p) => {
                    const r = p.getBoundingClientRect();
                    const seen = r.width > 0 && r.top < innerHeight && r.bottom > 0;
                    return seen && !p.querySelector('img');
                  }).length,
              ),
            { timeout: 60_000 },
          )
          .toBe(0);
        await me.page.waitForTimeout(800);
        const png = (await me.page.screenshot()).toString('base64');
        await paper.setContent(
          `<meta name="viewport" content="width=device-width"><body style="margin:0;background:#2f6b3a;color:#fff;font:700 16px/30px sans-serif">
            <p style="margin:0 10px;height:30px">改後 ${name} ${width}×${height}</p>
            <img style="display:block;width:${width}px" src="data:image/png;base64,${png}">`,
        );
        await paper.locator('img').evaluate((img: HTMLImageElement) => img.decode());
        await paper.screenshot({ path: `${dir}/${name.replaceAll(' ', '_')}_${width}x${height}.png` });
        await me.page.bringToFront();
      };
      const both = async (name: string) => {
        await shot(`${name} 音樂開`);
        await reachable(me.button('關掉音樂'));
        await me.button('關掉音樂').tap();
        await shot(`${name} 音樂關`);
        await reachable(me.button('打開音樂'));
        await me.button('打開音樂').tap();
      };

      await me.page.goto('/');
      await both('首頁');
      await gather([me], '4-1');
      const invite = me.button(/^邀請朋友$/);
      await reachable(invite, me.button('離開房間'), me.button('聲音'));
      await both('大廳');

      // 「房號」、四碼、邀請都在按鈕裡：上面一排是「房號」和邀請，下面是四碼。按在哪裡都是同一顆按鈕
      const fit = await invite.evaluate((el) => {
        const room = el.getBoundingClientRect();
        const parts = [...el.children].map((c) => c.getBoundingClientRect());
        const [label, digits, ask] = parts;
        const middle = (r: DOMRect) => [r.left + r.width / 2, r.top + r.height / 2] as const;
        return {
          top: Math.min(label!.top, ask!.top) - room.top,
          bottom: room.bottom - digits!.bottom,
          row: Math.abs(middle(label!)[1] - middle(ask!)[1]),
          under: digits!.top - Math.max(label!.bottom, ask!.bottom),
          tap: parts.every((r) => el.contains(document.elementFromPoint(...middle(r)))),
        };
      });
      expect(fit.top).toBeGreaterThanOrEqual(2);
      expect(fit.bottom).toBeGreaterThanOrEqual(2);
      expect(fit.row).toBeLessThan(2);
      expect(fit.under).toBeGreaterThanOrEqual(0);
      expect(fit.tap).toBe(true);

      // 最寬的房號也放得下，字沒有跑出按鈕
      const code = invite.locator('b');
      const real = (await code.textContent())!;
      const write = (text: string) => code.evaluate((el, t) => el.replaceChildren(t), text);
      await write('WMWM');
      const spare = await invite.evaluate((el) => {
        const room = el.getBoundingClientRect();
        return Math.min(
          ...[...el.children].map((c) => {
            const range = document.createRange();
            range.selectNodeContents(c);
            return room.right - range.getBoundingClientRect().right;
          }),
        );
      });
      expect(spare).toBeGreaterThanOrEqual(2);
      await shot('大廳 最寬的房號');
      await write(real);

      await startLevel([me]);
      await me.page.waitForTimeout(3000);
      await me.button('暫停').tap();
      await both('暫停');
      await reachable(me.page.getByLabel('音樂音量'), me.page.getByLabel('音效音量'));
      expect(me.errors).toEqual([]);
    });
  }
});
