import { type Browser, type BrowserContext, expect, type Page, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { DEFAULT_LOOK } from '../../src/shared/look.ts';
import { Cook, closeAll } from './cook.ts';
import { NodeChef } from './node-chef.ts';
import { PLAYERS } from './players.mjs';

/** 只用來拍照給人看，不合進工作分支 */
const VER = process.env.SHOT_VER ?? 'after';
const WHAT = process.env.SHOT_WHAT ?? 'stills';
const after = VER === 'after';

const SMALL = { width: 667, height: 325 };
const BIG = { width: 844, height: 390 };
const NOTCH = { top: 0, right: 47, bottom: 21, left: 47 };
const NONE = { top: 0, right: 0, bottom: 0, left: 0 };
type Safe = typeof NONE;
const IPHONE = (v: string) =>
  `Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/${v} Mobile/15E148 Safari/604.1`;
const MESSENGER =
  'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 [FBAN/MessengerForiOS;FBAV/500.0]';
const ANDROID =
  'Mozilla/5.0 (Linux; Android 16; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36';

test.afterEach(closeAll);

async function shoot(page: Page, name: string): Promise<void> {
  const data = await page.screenshot({ type: 'jpeg', quality: 80, timeout: 120_000 });
  const text = data.toString('base64');
  for (let at = 0; at < text.length; at += 6000) console.log(`IMG ${name} ${text.slice(at, at + 6000)}`);
}

/** 沒有顯示卡，全速畫會卡住：一秒只畫 5 次 */
const slow = (c: BrowserContext) =>
  c.addInitScript(() => {
    window.requestAnimationFrame = (f) => window.setTimeout(() => f(performance.now()), 200);
    window.cancelAnimationFrame = (n) => window.clearTimeout(n);
  });

async function notch(page: Page, safe: Safe): Promise<void> {
  const cdp = await page.context().newCDPSession(page);
  await cdp
    .send('Emulation.setSafeAreaInsetsOverride' as never, { insets: safe } as never)
    .catch((e: unknown) => {
      console.log('safe area', String(e));
    });
}

const saved = (n: number, name: string, who: number) =>
  JSON.stringify({
    profile: { ...PLAYERS[n]!, name, look: { ...DEFAULT_LOOK, hat: n % 4, hair: n % 3, apron: n % 5, who } },
    named: true,
    dirty: true,
  });

interface Opts {
  n?: number;
  name?: string;
  who?: number;
  safe?: Safe;
  ua?: string;
  standalone?: boolean;
  /** 看過加到主畫面的教學了 */
  seen?: boolean;
  keyboard?: boolean;
}

async function open(browser: Browser, size: { width: number; height: number }, o: Opts = {}): Promise<Cook> {
  const context = await browser.newContext({ viewport: size, ...(o.ua ? { userAgent: o.ua } : {}) });
  await slow(context);
  if (o.seen !== false) await context.addInitScript(() => localStorage.setItem('messy-pot.home-screen', '1'));
  if (o.standalone)
    await context.addInitScript(() => Object.defineProperty(navigator, 'standalone', { get: () => true }));
  if (o.keyboard)
    await context.addInitScript(() => {
      const v = new EventTarget() as EventTarget & Record<string, number>;
      let up = 0;
      Object.defineProperties(v, {
        width: { get: () => innerWidth },
        height: { get: () => innerHeight - up },
        offsetLeft: { get: () => 0 },
        offsetTop: { get: () => 0 },
        scale: { get: () => 1 },
      });
      Object.defineProperty(window, 'visualViewport', { value: v });
      (window as never as Record<string, unknown>).keyboard = (h: number) => {
        up = h;
        v.dispatchEvent(new Event('resize'));
        document.getElementById('kb')?.remove();
        if (!h) return;
        const k = document.createElement('div');
        k.id = 'kb';
        k.textContent = '鍵盤（模擬）';
        k.style.cssText = `position:fixed;left:0;right:0;bottom:0;height:${h}px;background:#cfd3da;color:#555;z-index:99999;display:grid;place-items:center;font:20px sans-serif`;
        document.body.append(k);
      };
    });
  const cook = await Cook.open(context, o.name ?? '小宇');
  if (o.n !== undefined) {
    await cook.page.addInitScript(
      (t) => {
        if (!localStorage.getItem('messy-pot.profile')) localStorage.setItem('messy-pot.profile', t);
      },
      saved(o.n, o.name ?? '小宇', o.who ?? 0),
    );
  }
  if (o.safe) {
    cook.safe = o.safe;
    await notch(cook.page, o.safe);
  }
  return cook;
}

/** 畫面上有沒有不該出現的字、超出畫面或超出框的東西 */
async function sanity(page: Page, name: string): Promise<void> {
  const bad = await page.evaluate(() => {
    const out: string[] = [];
    const box = document.querySelector('.ui')?.getBoundingClientRect();
    if (!box) return ['沒有 .ui'];
    for (const e of document.querySelectorAll<HTMLElement>('.ui *')) {
      const own = [...e.childNodes]
        .filter((n) => n.nodeType === 3)
        .map((n) => n.textContent)
        .join('');
      if (/NaN|undefined|--:--|\bnull\b/.test(own)) out.push(`字：${own}`);
      if (e.closest('.spoken,.scroll')) continue;
      const r = e.getBoundingClientRect();
      if (!r.width || !own.trim()) continue;
      if (
        r.left < box.left - 1 ||
        r.right > box.right + 1 ||
        r.top < box.top - 1 ||
        r.bottom > box.bottom + 1
      )
        out.push(`出界：${own}`);
      if (e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).display !== 'inline')
        out.push(`太長：${own}`);
    }
    const canvas = document.querySelector('canvas')?.getBoundingClientRect();
    if (canvas && (Math.abs(canvas.width - innerWidth) > 1 || Math.abs(canvas.height - innerHeight) > 1))
      out.push(`畫布 ${canvas.width}x${canvas.height}，視窗 ${innerWidth}x${innerHeight}`);
    return out;
  });
  console.log('CHECK', name, bad.length ? bad.join('｜') : '沒問題');
}

const settle = (page: Page, ms = 1500) => page.waitForTimeout(ms);
/** 模型載完 */
const dressed = (page: Page) => expect.poll(() => page.locator('.boot').count(), { timeout: 60_000 }).toBe(0);
const both = async (page: Page, name: string) => {
  await sanity(page, name);
  await shoot(page, name);
};

if (WHAT === 'fixes') {
  /** 手指點得到的範圍：從中心往四個方向找，還是點到同一顆的最遠距離 */
  const reach = (page: Page, sel: string) =>
    page.evaluate((s) => {
      const out: string[] = [];
      for (const e of document.querySelectorAll<HTMLElement>(s)) {
        e.scrollIntoView({ block: 'center' });
        const r = e.getBoundingClientRect();
        const [cx, cy] = [r.left + r.width / 2, r.top + r.height / 2];
        const far = (dx: number, dy: number) => {
          let n = 0;
          while (n < 90 && e.contains(document.elementFromPoint(cx + dx * n, cy + dy * n))) n += 0.5;
          return n;
        };
        const w = far(1, 0) + far(-1, 0);
        const h = far(0, 1) + far(0, -1);
        out.push(
          `${(e.ariaLabel ?? e.textContent ?? '').slice(0, 8)} 看起來${r.width.toFixed(1)}x${r.height.toFixed(1)} 點得到${w}x${h}`,
        );
      }
      return out;
    }, sel);
  for (const [label, size, safe] of [
    ['667x325', SMALL, NONE],
    ['844x390', BIG, NOTCH],
  ] as const) {
    test(`按鈕和造型 ${label}`, async ({ browser }) => {
      const c = await open(browser, size, { n: 1, safe, who: 0 });
      const { page } = c;
      await page.goto('/');
      await dressed(page);
      await settle(page);
      console.log('CHECK', `版本號_${label}`, (await reach(page, '.version')).join('｜'));
      await both(page, `小修_首頁_${label}`);
      await c.button('開房間').tap();
      await c.phase('lobby');
      await dressed(page);
      await c
        .button(/換造型/)
        .first()
        .tap();
      await settle(page, 4000);
      await both(page, `小修_造型_${label}`);
      const all = await reach(page, '.choices button');
      console.log(
        'CHECK',
        `造型選項_${label}`,
        all.length,
        '顆，不到 44 的：',
        all
          .filter((t) => {
            const [w, h] = t.split('點得到')[1]!.split('x').map(Number) as [number, number];
            return Math.min(w, h) < 44;
          })
          .join('｜') || '沒有',
        '例：',
        all.at(-1),
        all[0],
      );
    });
    test(`大廳一打開就拍 ${label}`, async ({ browser, baseURL }) => {
      const host = new URL(baseURL!).origin;
      const c = await open(browser, size, { n: 1, safe, who: 6 });
      const { page } = c;
      await page.goto('/');
      await dressed(page);
      await c.button('開房間').tap();
      await c.phase('lobby');
      const mates = ['小芳', '阿明', '大頭'].map(
        (name, i) => new NodeChef(c.room!.code, name, 2 + i, host, [7, 8, 1][i]!),
      );
      await expect.poll(() => c.room!.seats.length).toBe(4);
      for (const [k, ms] of [100, 800, 1500, 2500].entries()) {
        await settle(page, ms);
        const n = await page.evaluate(() => ({
          圖: document.querySelectorAll('.pic img').length,
          空: document.querySelectorAll('.pic:empty').length,
          朋友空: document.querySelectorAll('.friends .pic:empty').length,
          剪影: document.querySelectorAll('.friends .shade').length,
        }));
        console.log('CHECK', `大廳第${k}次_${label}`, JSON.stringify(n));
        await shoot(page, `小修_大廳_第${k}張_${label}`);
      }
      for (const m of mates) m.stop();
    });
  }
  test('一個人的今日菜單', async ({ browser }) => {
    const up = { width: 390, height: 844 };
    for (const [name, size, o] of [
      ['667x325', SMALL, {}],
      ['直的轉90度', up, { ua: IPHONE('27.1'), standalone: true }],
    ] as const) {
      const c = await open(browser, size, { n: 5, who: 8, ...o });
      const { page } = c;
      await page.goto('/');
      if (size === up) {
        await c.button('直接橫著玩').tap();
        c.turned = true;
      }
      await dressed(page);
      await c.button('開房間').tap();
      await c.phase('lobby');
      await settle(page, 700);
      await c.button(new RegExp(`^${levelById('4-1')!.name}，`)).tap();
      await expect.poll(() => c.room!.level, { timeout: 20_000 }).toBe('4-1');
      await c.button(/^開始/).tap();
      await page.locator('.today').waitFor({ timeout: 90_000 });
      await settle(page, 700);
      const n = await page.evaluate(() => ({
        空: document.querySelectorAll('.today .pic:empty').length,
        星星線: document.querySelector('.targets')?.textContent ?? '沒有',
      }));
      console.log('CHECK', `今日菜單_${name}`, JSON.stringify(n));
      await both(page, `小修_一個人_今日菜單_${name}`);
      await page.context().close();
    }
  });
  test('Android 加到主畫面', async ({ browser }) => {
    for (const [name, size] of [
      ['直的', { width: 412, height: 780 }],
      ['橫的', { width: 844, height: 340 }],
      ['小支橫的', SMALL],
    ] as const) {
      const c = await open(browser, size, { seen: false, ua: ANDROID });
      await c.page.goto('/');
      await c.page.evaluate(() => {
        const e = new Event('beforeinstallprompt', { cancelable: true });
        dispatchEvent(Object.assign(e, { prompt: async () => {}, userChoice: new Promise(() => {}) }));
      });
      await c.page.locator('.guide').waitFor();
      await settle(c.page, 1200);
      await shoot(c.page, `小修_Android${name}`);
      await c.page.context().close();
    }
  });
} else if (WHAT === 'stills') {
  for (const [label, size, safe] of [
    ['667x325', SMALL, NONE],
    ['844x390', BIG, NOTCH],
  ] as const) {
    test(`首頁和鍵盤 ${label}`, async ({ browser }) => {
      const c = await open(browser, size, { n: 0, safe, keyboard: true, who: 6 });
      const { page } = c;
      await page.goto('/');
      await dressed(page);
      await settle(page);
      await both(page, `首頁_${label}`);
      const kb = (h: number) =>
        page.evaluate((k) => (window as never as { keyboard(h: number): void }).keyboard(k), h);
      const tall = Math.round(size.height * 0.56);
      for (const [name, sel] of [
        ['打房號', '.join input'],
        ['打暱稱', '.field input'],
      ] as const) {
        await page.locator(sel).tap();
        await kb(tall);
        await settle(page, 700);
        await shoot(page, `鍵盤_${name}_${label}`);
        await kb(0);
        await page.locator(sel).blur();
        await settle(page, 400);
      }
      await page.locator('.account').tap();
      await page.locator('.dialog input, [role=dialog] input').first().tap();
      await kb(tall);
      await settle(page, 700);
      await shoot(page, `鍵盤_打ID_${label}`);
      await kb(0);
      const guest = await open(browser, size, { n: 2, safe, who: 7, name: '小芳' });
      await guest.page.goto('/r/K7M4');
      await dressed(guest.page);
      await settle(guest.page);
      await both(guest.page, `首頁_朋友邀請_${label}`);
      if (after) {
        await page.reload();
        await dressed(page);
        await page.locator('.version').tap();
        await settle(page, 800);
        await both(page, `更新內容_${label}`);
      }
    });

    test(`大廳 ${label}`, async ({ browser, baseURL }) => {
      const c = await open(browser, size, { n: 1, safe, who: 6 });
      const { page } = c;
      await page.goto('/');
      await c.button('開房間').tap();
      await c.phase('lobby');
      const mates = ['小芳', '阿明', '大頭'].map(
        (name, i) => new NodeChef(c.room!.code, name, 2 + i, new URL(baseURL!).origin, 7 + i > 8 ? 1 : 7 + i),
      );
      await expect.poll(() => c.room!.seats.length).toBe(4);
      await dressed(page);
      await settle(page, 2500);
      await both(page, `大廳_辣椒_${label}`);
      if (after) {
        for (const name of ['飯糰', '炸蝦']) {
          await c.button('下一個角色').tap();
          await settle(page, 1800);
          await both(page, `大廳_${name}_${label}`);
        }
      }
      await c
        .button(/換造型/)
        .first()
        .tap();
      await settle(page, 1800);
      await both(page, `造型_${label}`);
      await c
        .button('完成')
        .or(c.button(/返回|回/))
        .first()
        .tap({ timeout: 5000 })
        .catch(() => {});
      for (const m of mates) m.stop();
    });
  }

  if (after) {
    test('加到主畫面的教學', async ({ browser }) => {
      const one = async (name: string, size: { width: number; height: number }, o: Opts, path = '/') => {
        const c = await open(browser, size, { seen: false, ...o });
        await c.page.goto(path);
        if (o.ua === ANDROID)
          await c.page.evaluate(() => {
            const e = new Event('beforeinstallprompt', { cancelable: true });
            dispatchEvent(Object.assign(e, { prompt: async () => {}, userChoice: new Promise(() => {}) }));
          });
        await c.page.locator('.guide').waitFor();
        await settle(c.page, 1200);
        await shoot(c.page, `加到主畫面_${name}`);
        const bad = await c.page.evaluate(() => {
          const g = document.querySelector('.guide')!;
          const b = [...g.querySelectorAll('button')].map((x) => x.getBoundingClientRect());
          return `內容高 ${g.scrollHeight} 框 ${g.clientHeight}；按鈕 ${b.map((r) => `${r.width | 0}x${r.height | 0}@${r.bottom | 0}`)}`;
        });
        console.log('CHECK', `加到主畫面_${name}`, bad);
        await c.page.context().close();
      };
      await one('iPhone直的_iOS27', { width: 390, height: 664 }, { ua: IPHONE('27.1') });
      await one('iPhone直的_iOS26', { width: 390, height: 664 }, { ua: IPHONE('26.2') });
      await one('iPhone小支直的', { width: 375, height: 548 }, { ua: IPHONE('18.5') }, '/r/K7M4');
      await one('iPhone橫的', { width: 844, height: 340 }, { ua: IPHONE('27.1'), safe: NOTCH });
      await one('iPhone小支橫的_有房號', { width: 667, height: 325 }, { ua: IPHONE('27.1') }, '/r/K7M4');
      await one('iPhone直的_有房號', { width: 390, height: 664 }, { ua: IPHONE('27.1') }, '/r/K7M4');
      await one('Messenger裡直的', { width: 390, height: 664 }, { ua: MESSENGER }, '/r/K7M4');
      await one('Messenger裡橫的', { width: 667, height: 325 }, { ua: MESSENGER }, '/r/K7M4');
      await one('Android直的', { width: 412, height: 780 }, { ua: ANDROID });
      await one('Android橫的', { width: 844, height: 340 }, { ua: ANDROID });
      const c = await open(browser, { width: 390, height: 664 }, { ua: IPHONE('27.1') });
      await c.page.goto('/');
      await settle(c.page, 1500);
      await shoot(c.page, '轉向提示_網頁');
    });
  }

  test('從主畫面打開，直的橫的來回轉', async ({ browser }) => {
    const up = { width: 390, height: 844 };
    const c = await open(browser, up, {
      n: 5,
      who: 8,
      ua: IPHONE('27.1'),
      standalone: true,
      keyboard: true,
      name: '小宇',
    });
    const { page } = c;
    const TALL = { top: 47, right: 0, bottom: 34, left: 0 };
    const cdp = await page.context().newCDPSession(page);
    const pad = (insets: Safe) =>
      cdp.send('Emulation.setSafeAreaInsetsOverride' as never, { insets } as never).catch(() => {});
    await pad(TALL);
    await page.goto('/');
    await settle(page, 1500);
    await both(page, '主畫面版_直的_轉向提示');
    await c.button('直接橫著玩').tap();
    c.turned = true;
    await dressed(page);
    await settle(page);
    await both(page, '主畫面版_直的_首頁轉90度');
    await page.locator('.field input').tap();
    await page.evaluate(() => (window as never as { keyboard(h: number): void }).keyboard(336));
    await settle(page, 700);
    await shoot(page, '主畫面版_直的_打字轉90度');
    await page.evaluate(() => (window as never as { keyboard(h: number): void }).keyboard(0));
    await page.locator('.field input').blur();
    await settle(page, 600);
    const turn = async (size: typeof up, insets: Safe, name: string) => {
      await pad(insets);
      await page.setViewportSize(size);
      await page.evaluate(() => dispatchEvent(new Event('orientationchange')));
      await settle(page, 2200);
      await both(page, name);
    };
    await turn(BIG, NOTCH, '主畫面版_轉橫_首頁');
    await turn(up, TALL, '主畫面版_再轉直_首頁');
    await c.button('開房間').tap();
    await c.phase('lobby');
    await dressed(page);
    await settle(page);
    await both(page, '主畫面版_直的_大廳轉90度');
    await c.button(new RegExp(`^${levelById('4-1')!.name}，`)).tap();
    await expect.poll(() => c.room!.level, { timeout: 20_000 }).toBe('4-1');
    await c.button(/^開始/).tap();
    await page.locator('.today').waitFor({ timeout: 90_000 });
    await settle(page, 700);
    await both(page, '主畫面版_直的_今日菜單轉90度');
    await c
      .button(/^看好了/)
      .tap({ timeout: after ? 60_000 : 5000 })
      .catch((e) => {
        if (after) throw e;
      });
    await c.phase('playing', 40_000);
    await settle(page, 2600);
    await both(page, `主畫面版_直的_遊戲轉90度_${c.room!.level}`);
    await turn(BIG, NOTCH, '主畫面版_轉橫_遊戲');
    await turn(up, TALL, '主畫面版_再轉直_遊戲');
  });
} else {
  test(`${WHAT} 從菜單玩到結算`, async ({ browser, baseURL }) => {
    test.setTimeout(900_000);
    const id = WHAT;
    const level = levelById(id)!;
    const cooks = [
      await open(browser, SMALL, { n: 10, name: '小宇', who: 6 }),
      await open(browser, BIG, { n: 11, name: '小芳', who: 7, safe: NOTCH }),
    ] as const;
    const [a, b] = cooks;
    const tag = (c: Cook) => (c === a ? '667x325' : '844x390');
    await a.page.goto('/');
    await a.button('開房間').tap();
    await a.phase('lobby');
    const { code } = a.room!;
    await b.page.goto(`/r/${code}`);
    await b.phase('lobby');
    const origin = new URL(baseURL!).origin;
    const mates = [new NodeChef(code, '阿明', 12, origin, 8), new NodeChef(code, '大頭', 13, origin, 2)];
    await expect.poll(() => a.room!.seats.length, { timeout: 20_000 }).toBe(4);
    await a.button(new RegExp(`^${level.name}，`)).tap();
    await expect.poll(() => a.room!.level, { timeout: 20_000 }).toBe(id);
    await b.button('準備').tap();
    for (const m of mates) m.net.ready(true);
    await dressed(a.page);
    await settle(a.page);
    await both(a.page, `${id}_0大廳_667x325`);
    await a.button(/^開始/).tap();
    const pair = async (name: string) => {
      await Promise.all(cooks.map((c) => both(c.page, `${id}_${name}_${tag(c)}`)));
    };
    await Promise.all(cooks.map((c) => c.page.locator('.today').waitFor({ timeout: 90_000 })));
    if (after) await settle(a.page, 800);
    await pair('1今日菜單');
    await a
      .button(/^看好了/)
      .tap({ timeout: after ? 60_000 : 5000 })
      .catch((e) => {
        if (after) throw e;
      });
    if (after) {
      await expect.poll(() => a.room!.seats.filter((x) => x.loaded).length, { timeout: 10_000 }).toBe(3);
      await settle(a.page, 6500);
      console.log('CHECK', `${id} 少一個人按，等 6.5 秒後的階段`, a.room!.phase);
      await shoot(a.page, `${id}_2等其他人_667x325`);
    }
    if (b.room!.phase !== 'playing')
      await b
        .button(/^看好了/)
        .tap({ timeout: after ? 60_000 : 5000 })
        .catch((e) => {
          if (after) throw e;
        });
    for (const c of cooks) await c.phase('playing', 60_000);
    const began = Date.now();
    await pair('3第0秒');
    await settle(a.page, 1500);
    await pair('4開工後');
    const busy = () => a.orderList().length;
    const log = setInterval(() => {
      void a.page
        .locator('.time')
        .innerText({ timeout: 2000 })
        .catch(() => '沒看到')
        .then((t) =>
          console.log(
            'TICK',
            id,
            Math.round((Date.now() - began) / 1000),
            `時間 ${t}`,
            `單 ${busy()}`,
            `分 ${a.score()}`,
            a.room!.phase,
          ),
        );
    }, 10_000);
    let done = false;
    const work = cooks.map((c) => c.cookUntil(() => done, 300));
    const at = async (s: number) => {
      while ((Date.now() - began) / 1000 < s && a.room!.phase === 'playing') await a.page.waitForTimeout(300);
    };
    try {
      await at(18);
      await pair('5前段');
      await at(45);
      // 忙的時候：場上的單最多的一刻
      for (let k = 0; k < 60 && busy() < 3; k++) await a.page.waitForTimeout(500);
      await pair('6忙碌');
      for (const [i, m] of mates.entries()) m.net.emote(i);
      const shout = async (c: Cook, k: number) => {
        // 軟體畫圖一秒只有幾格，等「按得到」會等到過期：這裡只要畫面，直接按
        await c.page.evaluate(() => document.querySelector<HTMLElement>('.hand.face')?.click());
        await c.page.locator('.emotes').waitFor({ timeout: 8000 });
        await c.page.evaluate((n) => document.querySelectorAll<HTMLElement>('.emotes button')[n]?.click(), k);
      };
      await Promise.all([shout(a, 2), shout(b, 4)]).catch((e) =>
        console.log('emote', String(e).slice(0, 200)),
      );
      for (const [i, m] of mates.entries()) m.net.emote(i);
      await a.page.waitForTimeout(500);
      await pair('7喊話');
      await at(100);
      for (let k = 0; k < 40 && busy() < 3; k++) await a.page.waitForTimeout(500);
      await pair('8後段忙碌');
      await Promise.all(work);
      await a.phase('result', 400_000);
    } finally {
      done = true;
      clearInterval(log);
    }
    await settle(a.page, 6000);
    await pair('9結算');
    const r = a.room!.result;
    console.log('RESULT', id, JSON.stringify(r).slice(0, 700));
    for (const c of cooks) {
      console.log(
        'ERRORS',
        id,
        tag(c),
        JSON.stringify(c.errors).slice(0, 600),
        JSON.stringify(c.serverErrors),
      );
      expect(c.errors).toEqual([]);
    }
    for (const m of mates) m.stop();
  });
}
