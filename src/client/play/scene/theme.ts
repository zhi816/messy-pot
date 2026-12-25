import dolls from '../../../../assets/glb/characters/dolls.json' with { type: 'json' };
import dollsUrl from '../../../../assets/glb/characters/dolls-lite.glb?url';
import dining from '../../../../assets/glb/dining/dining.json' with { type: 'json' };
import diningUrl from '../../../../assets/glb/dining/dining-lite.glb?url';
import guests from '../../../../assets/glb/guests/guests.json' with { type: 'json' };
import guestsUrl from '../../../../assets/glb/guests/guests-lite.glb?url';
import shop15Url from '../../../../assets/glb/shops/1-5-lite.glb?url';
import shop16Url from '../../../../assets/glb/shops/1-6-lite.glb?url';
import shop36Url from '../../../../assets/glb/shops/3-6-lite.glb?url';
import shop41 from '../../../../assets/glb/shops/4-1.json' with { type: 'json' };
import shop41Url from '../../../../assets/glb/shops/4-1-lite.glb?url';
import shop45Url from '../../../../assets/glb/shops/4-5-lite.glb?url';
import shop46Url from '../../../../assets/glb/shops/4-6-lite.glb?url';
import shop55Url from '../../../../assets/glb/shops/5-5-lite.glb?url';
import tablesUrl from '../../../../assets/glb/shops/tables-lite.glb?url';
import toolsUrl from '../../../../assets/glb/shops/tools.glb?url';
import tools from '../../../../assets/glb/shops/tools.json' with { type: 'json' };
import type { LevelDef } from '../../../shared/levels/types.ts';
import { glbLoader, readParts } from './assets.ts';
import type { Kit, Part } from './kit.ts';
import { type Book, type DollBook, type GuestBook, type ShopPlan, Theme } from './theme-model.ts';

/**
 * 新一套模型（店面、公仔、豆豆客人、桌椅）的檔案。
 * 只有清單上的關卡會用到，進那一關才下載，不算在首次載入裡。
 * 4-1 走自己拆出的 4-1-lite.glb＋tools；雙畫面六關各走自己的 <關卡>-lite.glb＋tables-lite.glb。
 */

interface ShopFile {
  book: Book;
  plan: ShopPlan;
  parts: Part[];
}

const singlePlans = shop41.shops as unknown as Readonly<Record<string, ShopPlan>>;

const TWO_SCREEN_SHOPS: Readonly<
  Record<string, { url: string; loadBook: () => Promise<{ default: unknown }> }>
> = {
  '1-5': {
    url: shop15Url,
    loadBook: () => import('../../../../assets/glb/shops/1-5.json', { with: { type: 'json' } }),
  },
  '1-6': {
    url: shop16Url,
    loadBook: () => import('../../../../assets/glb/shops/1-6.json', { with: { type: 'json' } }),
  },
  '3-6': {
    url: shop36Url,
    loadBook: () => import('../../../../assets/glb/shops/3-6.json', { with: { type: 'json' } }),
  },
  '4-5': {
    url: shop45Url,
    loadBook: () => import('../../../../assets/glb/shops/4-5.json', { with: { type: 'json' } }),
  },
  '4-6': {
    url: shop46Url,
    loadBook: () => import('../../../../assets/glb/shops/4-6.json', { with: { type: 'json' } }),
  },
  '5-5': {
    url: shop55Url,
    loadBook: () => import('../../../../assets/glb/shops/5-5.json', { with: { type: 'json' } }),
  },
};

let sharedParts: Promise<readonly [Part[], Part[], Part[]]> | null = null;
let singleParts: Promise<readonly [Part[], Part[]]> | null = null;
let tablesData: Promise<{ parts: Part[]; book: Book }> | null = null;
const shopCache = new Map<string, Promise<ShopFile>>();

/** 桌椅、公仔、客人三份共用檔案；失敗了下次再試 */
function loadShared(): Promise<readonly [Part[], Part[], Part[]]> {
  if (!sharedParts) {
    const loader = glbLoader();
    sharedParts = Promise.all([diningUrl, dollsUrl, guestsUrl].map((url) => readParts(url, loader))).then(
      ([d, c, g]) => [d!, c!, g!] as const,
    );
    sharedParts.catch(() => {
      sharedParts = null;
    });
  }
  return sharedParts;
}

function loadSingleShop(): Promise<readonly [Part[], Part[]]> {
  if (!singleParts) {
    const loader = glbLoader();
    singleParts = Promise.all([shop41Url, toolsUrl].map((url) => readParts(url, loader))).then(
      ([s, t]) => [s!, t!] as const,
    );
    singleParts.catch(() => {
      singleParts = null;
    });
  }
  return singleParts;
}

function loadTables(): Promise<{ parts: Part[]; book: Book }> {
  if (!tablesData) {
    const loader = glbLoader();
    tablesData = Promise.all([
      readParts(tablesUrl, loader),
      import('../../../../assets/glb/shops/tables.json', { with: { type: 'json' } }),
    ]).then(([parts, mod]) => ({ parts, book: mod.default as unknown as Book }));
    tablesData.catch(() => {
      tablesData = null;
    });
  }
  return tablesData;
}

function loadTwoScreenShop(id: string): Promise<ShopFile> {
  let entry = shopCache.get(id);
  if (!entry) {
    const spec = TWO_SCREEN_SHOPS[id]!;
    const loader = glbLoader();
    entry = Promise.all([readParts(spec.url, loader), spec.loadBook()]).then(([parts, mod]) => {
      const raw = mod.default as unknown as Book & { shops: Readonly<Record<string, ShopPlan>> };
      return { parts, book: raw, plan: raw.shops[id]! };
    });
    entry.catch(() => {
      shopCache.delete(id);
    });
    shopCache.set(id, entry);
  }
  return entry;
}

/**
 * 換店並確認新畫面顯示完成後，釋放非本關的店面模型快取。
 * 共用的桌椅、公仔、客人（sharedParts）與大桌（tablesData）保留，避免下次切回重複下載。
 */
export function releaseOtherShops(keepIds: string | ReadonlySet<string> | null): void {
  const keep =
    keepIds === null ? new Set<string>() : typeof keepIds === 'string' ? new Set([keepIds]) : keepIds;
  if (!keep.has('4-1')) singleParts = null;
  for (const id of [...shopCache.keys()]) {
    if (!keep.has(id)) shopCache.delete(id);
  }
}

/** 目前仍留在快取裡的店面關卡 ID（供單元測試檢查） */
export function cachedShopIds(): string[] {
  const ids: string[] = [];
  if (singleParts !== null) ids.push('4-1');
  for (const id of shopCache.keys()) ids.push(id);
  return ids;
}

/** 共用桌椅、公仔、客人是否仍在快取中（供單元測試檢查） */
export function hasSharedCache(): boolean {
  return sharedParts !== null;
}

/** 這一關的新店面。地圖和店面對不起來就不用，免得牆蓋在走道上 */
export async function loadTheme(base: Kit, level: LevelDef): Promise<Theme | null> {
  const single = singlePlans[level.id];
  if (single) {
    if (single.map.join('\n') !== level.map.join('\n')) return null;
    const [[hall, doll, guest], [shop, tool]] = await Promise.all([loadShared(), loadSingleShop()]);
    return new Theme(base, level.id, single, {
      shop: { parts: shop, book: shop41 as unknown as Book },
      tools: { parts: tool, book: tools as unknown as Book },
      dining: { parts: hall, book: dining as unknown as Book },
      dolls: { parts: doll, book: dolls as unknown as DollBook },
      guests: { parts: guest, book: guests as unknown as GuestBook },
    });
  }
  if (!Object.hasOwn(TWO_SCREEN_SHOPS, level.id)) return null;
  const [[hall, doll, guest], table, shop] = await Promise.all([
    loadShared(),
    loadTables(),
    loadTwoScreenShop(level.id),
  ]);
  if (!shop.plan || shop.plan.map.join('\n') !== level.map.join('\n')) return null;
  return new Theme(base, level.id, shop.plan, {
    shop: { parts: shop.parts, book: shop.book },
    dining: { parts: hall, book: dining as unknown as Book },
    tables: table,
    dolls: { parts: doll, book: dolls as unknown as DollBook },
    guests: { parts: guest, book: guests as unknown as GuestBook },
  });
}
