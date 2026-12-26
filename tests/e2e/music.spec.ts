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
};

for (const [i, level] of LEVELS.filter((l) => !isSoon(l.id)).entries()) {
  test(`音樂 ${level.id}：進店換歌、暫停和切到背景會停、回大廳換回來`, async ({ browser }) => {
    const me = await Cook.open(await browser.newContext(), '小宇', i);
    const { page } = me;
    const files: string[] = [];
    page.on('request', (r) => {
      if (r.url().includes('.m4a')) files.push(r.url());
    });
    await listen(page);
    await gather([me], level.id);
    // 預設關閉，什麼都不下載
    expect(files).toEqual([]);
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

/** 拍照分支另外加的：不做菜，一直等到最後 30 秒，看有沒有換成快版 */
for (const [id, rush] of [
  ['4-1', '22.857'],
  ['5-1', '28.657'],
] as const) {
  test(`最後 30 秒 ${id} 換快版`, async ({ browser }) => {
    const me = await Cook.open(await browser.newContext(), '小宇', 0);
    await listen(me.page);
    await gather([me], id);
    await me.button('打開音樂').tap();
    await startLevel([me]);
    await expect.poll(() => playing(me.page), { timeout: 400_000 }).toEqual([rush]);
    console.log(`CHECK ${id} 換快版 tick ${me.tick} ${me.room!.phase}`);
    expect(me.room!.phase).toBe('playing');
    await me.phase('result', 90_000);
    await expect.poll(() => playing(me.page)).toEqual([SECONDS.lobby]);
    expect(me.errors).toEqual([]);
  });
}

/** 手指點得到的範圍 */
const reachable = async (...buttons: Locator[]) => {
  for (const b of buttons) {
    const box = (await b.boundingBox())!;
    const name = (await b.getAttribute('aria-label')) ?? '';
    console.log(`CHECK ${name} ${box.width.toFixed(1)}x${box.height.toFixed(1)}`);
    expect(Math.min(box.width, box.height), name).toBeGreaterThanOrEqual(44);
  }
};

test.describe('畫面', () => {
  test.skip(!process.env.MUSIC_SHOTS, '只有要拍給人看的時候才跑');

  const before = process.env.SHOT_VER === 'before';
  for (const [width, height, notch] of [
    [667, 325, false],
    [844, 390, false],
    [844, 390, true],
  ] as const) {
    if (before && width === 844 && !notch) continue;
    test(`音樂開關 ${width}x${height}${notch ? '瀏海' : ''}`, async ({ browser }) => {
      const context = await browser.newContext({ viewport: { width, height } });
      const me = await Cook.open(context, '小宇', 9);
      if (notch) {
        const cdp = await context.newCDPSession(me.page);
        const insets = { top: 0, right: 47, bottom: 21, left: 47 };
        await cdp.send('Emulation.setSafeAreaInsetsOverride' as never, { insets } as never);
      }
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
        await me.page.waitForTimeout(1500);
        const png = (await me.page.screenshot()).toString('base64');
        await paper.setContent(
          `<meta name="viewport" content="width=device-width"><body style="margin:0;background:#2f6b3a;color:#fff;font:700 16px/30px sans-serif">
            <p style="margin:0 10px;height:30px">${before ? '改前' : '改後'} ${name} ${width}×${height}</p>
            <img style="display:block;width:${width}px" src="data:image/png;base64,${png}">`,
        );
        await paper.locator('img').evaluate((img: HTMLImageElement) => img.decode());
        await paper.screenshot({
          type: 'jpeg',
          quality: 85,
          path: `${dir}/${before ? 'before' : 'after'}_${name.replaceAll(' ', '_')}_${width}x${height}${notch ? 'n' : ''}.jpg`,
        });
        await me.page.bringToFront();
      };
      const both = async (name: string) => {
        await shot(`${name} 音樂關`);
        await reachable(me.button('打開音樂'));
        await me.button('打開音樂').tap();
        await shot(`${name} 音樂開`);
        await reachable(me.button('關掉音樂'));
        await me.button('關掉音樂').tap();
      };

      if (before) {
        await me.page.goto('/');
        await shot('首頁');
        await gather([me], '4-1');
        await shot('大廳');
        await startLevel([me]);
        await me.page.waitForTimeout(3000);
        await me.button('暫停').tap();
        await shot('暫停');
        return;
      }
      await me.page.goto('/');
      await both('首頁');
      await gather([me], '4-1');
      const invite = me.button(/^邀請朋友$/);
      await reachable(invite, me.button('離開房間'), me.button('聲音'));
      await both('大廳 A 邀請有字');

      // 房號、四碼、邀請都在按鈕裡，上面一排是「房號」和邀請，下面是四碼
      const inside = () =>
        invite.evaluate((el) => {
          const room = el.getBoundingClientRect();
          const [label, digits, ask] = [...el.children].map((c) => c.getBoundingClientRect());
          return {
            top: label!.top - room.top,
            bottom: room.bottom - digits!.bottom,
            row: Math.abs((label!.top + label!.bottom - ask!.top - ask!.bottom) / 2),
            under: digits!.top - ask!.bottom,
          };
        });
      const fit = await inside();
      console.log('CHECK 邀請按鈕', JSON.stringify(fit));
      expect(fit.top).toBeGreaterThanOrEqual(2);
      expect(fit.bottom).toBeGreaterThanOrEqual(2);
      expect(fit.row).toBeLessThan(2);
      expect(fit.under).toBeGreaterThanOrEqual(0);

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
      console.log(`CHECK 房號右邊剩 ${spare}`);
      expect(spare).toBeGreaterThanOrEqual(2);
      await shot('大廳 A 最寬的房號');
      await write(real);

      // B：只留圖示，給人比較用，遊戲裡沒有這一種
      const icon = await me.page.addStyleTag({
        content: `.btn.code { gap: 0 0.2rem; padding: 0 0.4rem 0.2rem 0.7rem; }
          .btn.code small { align-self: end; }
          .btn.code b { grid-column: 1; align-self: start; font-size: 1.5rem; }
          .btn.code span { grid-column: 2; grid-row: 1 / 3; align-self: center; justify-content: center; width: 2.6rem; height: 2.6rem; padding: 0; border-radius: 50%; font-size: 0; gap: 0; }
          .btn.code .icon { width: 1.6rem; height: 1.6rem; stroke-width: 2.4; }`,
      });
      await both('大廳 B 只有圖示');
      await icon.evaluate((el) => (el as Element).remove());

      await startLevel([me]);
      await me.page.waitForTimeout(3000);
      await me.button('暫停').tap();
      await both('暫停');
      await reachable(me.page.getByLabel('音樂音量'), me.page.getByLabel('音效音量'));
      expect(me.errors).toEqual([]);
    });
  }
});
