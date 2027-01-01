import { readFileSync } from 'node:fs';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { SHOP_LEVELS, TILE, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { Cast, type DollBook } from '../../../src/client/play/scene/cast.ts';
import type { Part } from '../../../src/client/play/scene/kit.ts';
import { Kit, type Manifest } from '../../../src/client/play/scene/kit.ts';
import { levelById } from '../../../src/shared/levels/index.ts';

// 用真實 assets/glb 的內容來回傳，只統計每個 GLB 被 readParts 呼叫幾次，並可控制延遲解析時機
const loadedUrls: string[] = [];
const gates = new Map<string, () => void>();
const pending = new Map<string, Promise<void>>();

const realParts = new Map<string, Part[]>();

async function loadRealFile(rel: string): Promise<Part[]> {
  const hit = realParts.get(rel);
  if (hit) return hit;
  const { glbLoader, partsOf } = await vi.importActual<
    typeof import('../../../src/client/play/scene/assets.ts')
  >('../../../src/client/play/scene/assets.ts');
  const buf = readFileSync(new URL(`../../../assets/glb/${rel}`, import.meta.url));
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength) as ArrayBuffer;
  const parts = partsOf((await glbLoader().parseAsync(ab, '')).scene);
  realParts.set(rel, parts);
  return parts;
}

function fileFromUrl(url: string): string {
  const match = url.match(/([0-9a-zA-Z_-]+(?:-lite)?\.glb)/);
  if (!match) throw new Error(`無法辨識測試 URL: ${url}`);
  const name = match[1]!;
  if (name === 'dolls-lite.glb') return 'characters/dolls-lite.glb';
  if (name === 'dining-lite.glb') return 'dining/dining-lite.glb';
  if (name === 'guests-lite.glb') return 'guests/guests-lite.glb';
  if (name === 'kitchen-kit-lite.glb') return 'kitchen/kitchen-kit-lite.glb';
  if (name === 'items.glb') return 'ingredients/items.glb';
  if (name === 'old-guests.glb') return 'guests/old-guests.glb';
  if (name === 'foods-lite.glb') return 'ingredients/foods-lite.glb';
  return `shops/${name}`;
}

vi.mock('../../../src/client/play/scene/assets.ts', async () => {
  const actual = await vi.importActual<typeof import('../../../src/client/play/scene/assets.ts')>(
    '../../../src/client/play/scene/assets.ts',
  );
  return {
    ...actual,
    readParts: async (url: string): Promise<Part[]> => {
      const rel = fileFromUrl(url);
      loadedUrls.push(rel);
      const gate = pending.get(rel);
      if (gate) {
        await gate;
        pending.delete(rel);
      }
      return loadRealFile(rel);
    },
  };
});

function defer(rel: string): () => void {
  let resolve!: () => void;
  const p = new Promise<void>((r) => {
    resolve = r;
  });
  pending.set(rel, p);
  gates.set(rel, resolve);
  return () => {
    resolve();
    gates.delete(rel);
  };
}

function countLoads(rel: string): number {
  return loadedUrls.filter((u) => u === rel).length;
}

async function makeBaseKit(): Promise<Kit> {
  const manifest = JSON.parse(
    readFileSync(new URL('../../../assets/glb/manifest.json', import.meta.url), 'utf8'),
  ) as Manifest;
  const foods = JSON.parse(
    readFileSync(new URL('../../../assets/glb/ingredients/foods.json', import.meta.url), 'utf8'),
  );
  const dolls = JSON.parse(
    readFileSync(new URL('../../../assets/glb/characters/dolls.json', import.meta.url), 'utf8'),
  ) as DollBook;
  const [kitchen, items, oldGuests, food, cast] = await Promise.all(
    [
      'kitchen/kitchen-kit-lite.glb',
      'ingredients/items.glb',
      'guests/old-guests.glb',
      'ingredients/foods-lite.glb',
      'characters/dolls-lite.glb',
    ].map(loadRealFile),
  );
  return new Kit([
    kitchen!,
    items!,
    oldGuests!,
    manifest,
    { parts: food!, book: foods },
    new Cast({ parts: cast!, book: dolls }),
  ]);
}

describe('W58：換店釋放上一間店面模型快取（theme.ts）', () => {
  beforeEach(() => {
    loadedUrls.length = 0;
    gates.clear();
    pending.clear();
    vi.resetModules();
  });

  it('重玩同一關（4-1 → 4-1、4-5 → 4-5）不重新下載', async () => {
    const theme = await import('../../../src/client/play/scene/theme.ts');
    const kit = await makeBaseKit();
    const lv41 = levelById('4-1')!;
    const lv45 = levelById('4-5')!;

    expect(await theme.loadTheme(kit, lv41)).not.toBeNull();
    theme.releaseOtherShops('4-1');
    expect(await theme.loadTheme(kit, lv41)).not.toBeNull();
    expect(countLoads('shops/4-1-lite.glb')).toBe(1);
    expect(countLoads('shops/tools.glb')).toBe(1);
    expect(countLoads('dining/dining-lite.glb')).toBe(1);
    // 公仔跟著基本模型（loadKit）載入一次，店面不再自己載
    expect(countLoads('characters/dolls-lite.glb')).toBe(0);
    expect(countLoads('guests/guests-lite.glb')).toBe(1);

    expect(await theme.loadTheme(kit, lv45)).not.toBeNull();
    theme.releaseOtherShops('4-5');
    expect(await theme.loadTheme(kit, lv45)).not.toBeNull();
    expect(countLoads('shops/4-5-lite.glb')).toBe(1);
    expect(countLoads('shops/tables-lite.glb')).toBe(1);
    expect(theme.cachedShopIds()).toEqual(['4-5']);
    expect(theme.hasSharedCache()).toBe(true);
  });

  it('4-1 → 3-1（非主題關）：釋放 4-1 但保留共用桌椅、公仔、客人；回到 4-1 只重抓店面', async () => {
    const theme = await import('../../../src/client/play/scene/theme.ts');
    const kit = await makeBaseKit();
    const lv41 = levelById('4-1')!;

    await theme.loadTheme(kit, lv41);
    expect(theme.cachedShopIds()).toEqual(['4-1']);
    expect(theme.hasSharedCache()).toBe(true);

    // 切到非主題關 3-1
    theme.releaseOtherShops('3-1');
    expect(theme.cachedShopIds()).toEqual([]);
    expect(theme.hasSharedCache()).toBe(true);

    // 再回到 4-1：只重載 4-1 與 tools，共用檔不重複下載
    await theme.loadTheme(kit, lv41);
    expect(countLoads('shops/4-1-lite.glb')).toBe(2);
    expect(countLoads('shops/tools.glb')).toBe(2);
    expect(countLoads('dining/dining-lite.glb')).toBe(1);
    // 公仔跟著基本模型（loadKit）載入一次，店面不再自己載
    expect(countLoads('characters/dolls-lite.glb')).toBe(0);
    expect(countLoads('guests/guests-lite.glb')).toBe(1);
  });

  it('4-1 → 4-5 下載中仍保留 4-1，新店顯示完成後才放掉 4-1', async () => {
    const theme = await import('../../../src/client/play/scene/theme.ts');
    const kit = await makeBaseKit();
    const lv41 = levelById('4-1')!;
    const lv45 = levelById('4-5')!;

    await theme.loadTheme(kit, lv41);
    expect(theme.cachedShopIds()).toEqual(['4-1']);

    const release45 = defer('shops/4-5-lite.glb');
    const p45 = theme.loadTheme(kit, lv45);
    await Promise.resolve();
    // 4-5 尚未下載完成前，keep 同時含 4-1 與 4-5，不會誤放 4-1
    theme.releaseOtherShops(new Set(['4-1', '4-5']));
    expect(theme.cachedShopIds().sort()).toEqual(['4-1', '4-5']);

    release45();
    expect(await p45).not.toBeNull();
    // 確認 4-5 顯示完成後放掉 4-1
    theme.releaseOtherShops('4-5');
    expect(theme.cachedShopIds()).toEqual(['4-5']);
    expect(theme.hasSharedCache()).toBe(true);
  });

  it('大廳連換兩次關卡（4-1 → 4-5 載入中 → 4-6 載入完成）：不留過期店面', async () => {
    const theme = await import('../../../src/client/play/scene/theme.ts');
    const kit = await makeBaseKit();
    const lv41 = levelById('4-1')!;
    const lv45 = levelById('4-5')!;
    const lv46 = levelById('4-6')!;

    await theme.loadTheme(kit, lv41);
    const release45 = defer('shops/4-5-lite.glb');
    const p45 = theme.loadTheme(kit, lv45);
    const p46 = theme.loadTheme(kit, lv46);

    expect(await p46).not.toBeNull();
    // 4-6 已顯示完成，4-5 仍在下載中先保留在 keep，4-1 放掉
    theme.releaseOtherShops(new Set(['4-6', '4-5']));
    expect(theme.cachedShopIds().sort()).toEqual(['4-5', '4-6']);

    // 過期的 4-5 回來後立即釋放，最後只留 4-6 與共用模型
    release45();
    await p45;
    theme.releaseOtherShops('4-6');
    expect(theme.cachedShopIds()).toEqual(['4-6']);
    expect(theme.hasSharedCache()).toBe(true);
  });

  it('4-1 → 4-2 → 4-3 → 4-4 → 5-1 → 5-2 依序切換：每步只留新關卡，共用檔與 tools.glb 各只載入 1 次', async () => {
    const theme = await import('../../../src/client/play/scene/theme.ts');
    const kit = await makeBaseKit();
    const ids = ['4-1', '4-2', '4-3', '4-4', '5-1', '5-2'] as const;
    for (const id of ids) {
      expect(await theme.loadTheme(kit, levelById(id)!)).not.toBeNull();
      theme.releaseOtherShops(id);
      expect(theme.cachedShopIds()).toEqual([id]);
    }
    expect(countLoads('shops/tools.glb')).toBe(1);
    expect(countLoads('dining/dining-lite.glb')).toBe(1);
    // 公仔跟著基本模型（loadKit）載入一次，店面不再自己載
    expect(countLoads('characters/dolls-lite.glb')).toBe(0);
    expect(countLoads('guests/guests-lite.glb')).toBe(1);
    for (const id of ids) {
      expect(countLoads(`shops/${id}-lite.glb`)).toBe(1);
    }
  });

  it('4-2 → 4-5 → 4-2：切到雙畫面店會放掉 4-2 與 tools.glb，切回後兩者都重抓', async () => {
    const theme = await import('../../../src/client/play/scene/theme.ts');
    const kit = await makeBaseKit();
    const lv42 = levelById('4-2')!;
    const lv45 = levelById('4-5')!;
    expect(await theme.loadTheme(kit, lv42)).not.toBeNull();
    theme.releaseOtherShops('4-2');
    expect(await theme.loadTheme(kit, lv45)).not.toBeNull();
    theme.releaseOtherShops('4-5');
    expect(await theme.loadTheme(kit, lv42)).not.toBeNull();
    expect(countLoads('shops/4-2-lite.glb')).toBe(2);
    expect(countLoads('shops/tools.glb')).toBe(2);
  });

  it('4-1 → 4-2 下載中保留兩間，完成後只留 4-2 且 tools.glb 仍只載入 1 次', async () => {
    const theme = await import('../../../src/client/play/scene/theme.ts');
    const kit = await makeBaseKit();
    const lv41 = levelById('4-1')!;
    const lv42 = levelById('4-2')!;
    expect(await theme.loadTheme(kit, lv41)).not.toBeNull();
    const release42 = defer('shops/4-2-lite.glb');
    const p42 = theme.loadTheme(kit, lv42);
    await Promise.resolve();
    theme.releaseOtherShops(new Set(['4-1', '4-2']));
    expect(theme.cachedShopIds().sort()).toEqual(['4-1', '4-2']);
    release42();
    expect(await p42).not.toBeNull();
    theme.releaseOtherShops('4-2');
    expect(theme.cachedShopIds()).toEqual(['4-2']);
    expect(countLoads('shops/tools.glb')).toBe(1);
    expect(theme.hasSharedCache()).toBe(true);
  });
});

describe('店裡的桌子照地圖擺：方向和範圍一致（問題 44）', () => {
  // 椅子和盤子照地圖的格子擺，桌子模型蓋不到自己的格子，客人就坐得離桌子很遠
  it.each([...SHOP_LEVELS])('%s', async (id) => {
    const theme = await import('../../../src/client/play/scene/theme.ts');
    const level = levelById(id)!;
    const shop = (await theme.loadTheme(await makeBaseKit(), level))!;
    for (const t of level.tables ?? []) {
      const { p } = shop.table(level, t);
      for (const [axis, center] of [
        [0, worldX(level.map[0]!.length, t.at[0] + (t.size[0] - 1) / 2)],
        [2, worldZ(level.map.length, t.at[1] + (t.size[1] - 1) / 2)],
      ] as const) {
        const v = p.filter((_, i) => i % 3 === axis);
        const [lo, hi] = [Math.min(...v), Math.max(...v)];
        const cells = t.size[axis === 0 ? 0 : 1];
        const where = `${id} ${t.kind} ${t.at} 軸 ${axis}`;
        expect(Math.abs(hi - lo - cells * TILE), where).toBeLessThan(0.2);
        expect(Math.abs((hi + lo) / 2 - center), where).toBeLessThan(0.08);
      }
    }
  });
});

describe('載入店面時套用模型修正（問題 50 的紅線框、窯底、食材箱）', () => {
  it('theme.ts 讀到的店面模型一定經過 withShopPropRepairs', async () => {
    vi.resetModules();
    const repaired: string[] = [];
    const model = '../../../src/client/play/scene/theme-model.ts';
    vi.doMock(model, async () => {
      const actual =
        await vi.importActual<typeof import('../../../src/client/play/scene/theme-model.ts')>(model);
      return {
        ...actual,
        withShopPropRepairs: (...args: Parameters<typeof actual.withShopPropRepairs>) => {
          repaired.push(args[0]);
          return actual.withShopPropRepairs(...args);
        },
      };
    });
    const theme = await import('../../../src/client/play/scene/theme.ts');
    expect(await theme.loadTheme(await makeBaseKit(), levelById('4-4')!)).not.toBeNull();
    expect(repaired).toEqual(['4-4']);
    vi.doUnmock(model);
  });
});

describe('有正式模型的多格桌用模型，不用暫時造型（問題 44）', () => {
  // 暫時造型的範圍和模型一樣，上面那組量範圍的測試分不出來
  it.each([
    ['4-3', 'table_bar'],
    ['4-5', 'table_long'],
  ])('%s 用 %s，寬度蓋得住盤子', async (id, node) => {
    const theme = await import('../../../src/client/play/scene/theme.ts');
    const level = levelById(id)!;
    const shop = (await theme.loadTheme(await makeBaseKit(), level))!;
    const t = level.tables![0]!;
    const { p } = shop.table(level, t, 0);
    const parts = (await loadRealFile('dining/dining-lite.glb')).filter((part) => part.name === node);
    expect(p.length).toBe(parts.reduce((sum, part) => sum + part.p.length, 0));
    const narrow = t.size[1] > t.size[0] ? 0 : 2;
    const v = p.filter((_, i) => i % 3 === narrow);
    // 盤子照 model/plates.ts 的桌面擺：格子寬減 0.08
    expect(Math.max(...v) - Math.min(...v)).toBeGreaterThan(Math.min(...t.size) * TILE - 0.081);
  });
});
