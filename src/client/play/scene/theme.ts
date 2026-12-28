import dining from '../../../../assets/glb/dining/dining.json' with { type: 'json' };
import diningUrl from '../../../../assets/glb/dining/dining-lite.glb?url';
import guests from '../../../../assets/glb/guests/guests.json' with { type: 'json' };
import guestsUrl from '../../../../assets/glb/guests/guests-lite.glb?url';
import shop11Url from '../../../../assets/glb/shops/1-1-lite.glb?url';
import shop12Url from '../../../../assets/glb/shops/1-2-lite.glb?url';
import shop13Url from '../../../../assets/glb/shops/1-3-lite.glb?url';
import shop14Url from '../../../../assets/glb/shops/1-4-lite.glb?url';
import shop15Url from '../../../../assets/glb/shops/1-5-lite.glb?url';
import shop16Url from '../../../../assets/glb/shops/1-6-lite.glb?url';
import shop21Url from '../../../../assets/glb/shops/2-1-lite.glb?url';
import shop22Url from '../../../../assets/glb/shops/2-2-lite.glb?url';
import shop23Url from '../../../../assets/glb/shops/2-3-lite.glb?url';
import shop24Url from '../../../../assets/glb/shops/2-4-lite.glb?url';
import shop25Url from '../../../../assets/glb/shops/2-5-lite.glb?url';
import shop26Url from '../../../../assets/glb/shops/2-6-lite.glb?url';
import shop36Url from '../../../../assets/glb/shops/3-6-lite.glb?url';
import shop41Url from '../../../../assets/glb/shops/4-1-lite.glb?url';
import shop42Url from '../../../../assets/glb/shops/4-2-lite.glb?url';
import shop43Url from '../../../../assets/glb/shops/4-3-lite.glb?url';
import shop44Url from '../../../../assets/glb/shops/4-4-lite.glb?url';
import shop45Url from '../../../../assets/glb/shops/4-5-lite.glb?url';
import shop46Url from '../../../../assets/glb/shops/4-6-lite.glb?url';
import shop51Url from '../../../../assets/glb/shops/5-1-lite.glb?url';
import shop52Url from '../../../../assets/glb/shops/5-2-lite.glb?url';
import shop53Url from '../../../../assets/glb/shops/5-3-lite.glb?url';
import shop54Url from '../../../../assets/glb/shops/5-4-lite.glb?url';
import shop55Url from '../../../../assets/glb/shops/5-5-lite.glb?url';
import shop56Url from '../../../../assets/glb/shops/5-6-lite.glb?url';
import tablesUrl from '../../../../assets/glb/shops/tables-lite.glb?url';
import toolsUrl from '../../../../assets/glb/shops/tools.glb?url';
import tools from '../../../../assets/glb/shops/tools.json' with { type: 'json' };
import type { LevelDef } from '../../../shared/levels/types.ts';
import { glbLoader, readParts } from './assets.ts';
import type { Kit, Part } from './kit.ts';
import { type Book, type GuestBook, type ShopPlan, Theme, withShopPropRepairs } from './theme-model.ts';

/**
 * 新一套模型（店面、豆豆客人、桌椅）的檔案。
 * 只有清單上的關卡會用到，進那一關才下載，不算在首次載入裡。
 * 單畫面店面（4-1 到 4-4、5-1 到 5-4）各走自己的 <關卡>-lite.glb＋共用的 tools.glb；
 * 雙畫面六關各走自己的 <關卡>-lite.glb＋tables-lite.glb。
 */

interface ShopFile {
  book: Book;
  plan: ShopPlan;
  parts: Part[];
}

interface ShopSpec {
  url: string;
  loadBook: () => Promise<{ default: unknown }>;
}

const SINGLE_SCREEN_SHOPS: Readonly<Record<string, ShopSpec>> = {
  '1-1': {
    url: shop11Url,
    loadBook: () => import('../../../../assets/glb/shops/1-1.json', { with: { type: 'json' } }),
  },
  '1-2': {
    url: shop12Url,
    loadBook: () => import('../../../../assets/glb/shops/1-2.json', { with: { type: 'json' } }),
  },
  '1-3': {
    url: shop13Url,
    loadBook: () => import('../../../../assets/glb/shops/1-3.json', { with: { type: 'json' } }),
  },
  '1-4': {
    url: shop14Url,
    loadBook: () => import('../../../../assets/glb/shops/1-4.json', { with: { type: 'json' } }),
  },
  '2-1': {
    url: shop21Url,
    loadBook: () => import('../../../../assets/glb/shops/2-1.json', { with: { type: 'json' } }),
  },
  '2-2': {
    url: shop22Url,
    loadBook: () => import('../../../../assets/glb/shops/2-2.json', { with: { type: 'json' } }),
  },
  '2-3': {
    url: shop23Url,
    loadBook: () => import('../../../../assets/glb/shops/2-3.json', { with: { type: 'json' } }),
  },
  '2-4': {
    url: shop24Url,
    loadBook: () => import('../../../../assets/glb/shops/2-4.json', { with: { type: 'json' } }),
  },
  '2-5': {
    url: shop25Url,
    loadBook: () => import('../../../../assets/glb/shops/2-5.json', { with: { type: 'json' } }),
  },
  '2-6': {
    url: shop26Url,
    loadBook: () => import('../../../../assets/glb/shops/2-6.json', { with: { type: 'json' } }),
  },
  '4-1': {
    url: shop41Url,
    loadBook: () => import('../../../../assets/glb/shops/4-1.json', { with: { type: 'json' } }),
  },
  '4-2': {
    url: shop42Url,
    loadBook: () => import('../../../../assets/glb/shops/4-2.json', { with: { type: 'json' } }),
  },
  '4-3': {
    url: shop43Url,
    loadBook: () => import('../../../../assets/glb/shops/4-3.json', { with: { type: 'json' } }),
  },
  '4-4': {
    url: shop44Url,
    loadBook: () => import('../../../../assets/glb/shops/4-4.json', { with: { type: 'json' } }),
  },
  '5-1': {
    url: shop51Url,
    loadBook: () => import('../../../../assets/glb/shops/5-1.json', { with: { type: 'json' } }),
  },
  '5-2': {
    url: shop52Url,
    loadBook: () => import('../../../../assets/glb/shops/5-2.json', { with: { type: 'json' } }),
  },
  '5-3': {
    url: shop53Url,
    loadBook: () => import('../../../../assets/glb/shops/5-3.json', { with: { type: 'json' } }),
  },
  '5-4': {
    url: shop54Url,
    loadBook: () => import('../../../../assets/glb/shops/5-4.json', { with: { type: 'json' } }),
  },
};

const TWO_SCREEN_SHOPS: Readonly<Record<string, ShopSpec>> = {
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
  '5-6': {
    url: shop56Url,
    loadBook: () => import('../../../../assets/glb/shops/5-6.json', { with: { type: 'json' } }),
  },
};

let sharedParts: Promise<readonly [Part[], Part[]]> | null = null;
let toolsParts: Promise<Part[]> | null = null;
let tablesData: Promise<{ parts: Part[]; book: Book }> | null = null;
const shopCache = new Map<string, Promise<ShopFile>>();

/** 桌椅、客人兩份共用檔案；失敗了下次再試 */
function loadShared(): Promise<readonly [Part[], Part[]]> {
  if (!sharedParts) {
    const loader = glbLoader();
    sharedParts = Promise.all([diningUrl, guestsUrl].map((url) => readParts(url, loader))).then(
      ([d, g]) => [d!, g!] as const,
    );
    sharedParts.catch(() => {
      sharedParts = null;
    });
  }
  return sharedParts;
}

function loadTools(): Promise<Part[]> {
  if (!toolsParts) {
    const loader = glbLoader();
    toolsParts = readParts(toolsUrl, loader);
    toolsParts.catch(() => {
      toolsParts = null;
    });
  }
  return toolsParts;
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

function loadShop(id: string, spec: ShopSpec): Promise<ShopFile> {
  let entry = shopCache.get(id);
  if (!entry) {
    const loader = glbLoader();
    entry = Promise.all([readParts(spec.url, loader), spec.loadBook()]).then(([parts, mod]) => {
      const raw = mod.default as unknown as Book & { shops: Readonly<Record<string, ShopPlan>> };
      // 載入時修正：4-4 地板紅線框（問題 50）、重建店面的窯底／食材箱／飲料機（見 theme-model）
      return {
        parts: withShopPropRepairs(id, parts, raw),
        book: raw,
        plan: raw.shops[id]!,
      };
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
 * 單畫面共用廚具（tools.glb）在 keep 仍有任一單畫面店時保留，沒有任何一間屬於 SINGLE_SCREEN_SHOPS 時放掉。
 * 共用的桌椅、客人（sharedParts）與大桌（tablesData）保留，避免下次切回重複下載。
 */
export function releaseOtherShops(keepIds: string | ReadonlySet<string> | null): void {
  const keep =
    keepIds === null ? new Set<string>() : typeof keepIds === 'string' ? new Set([keepIds]) : keepIds;
  if (![...keep].some((id) => Object.hasOwn(SINGLE_SCREEN_SHOPS, id))) toolsParts = null;
  for (const id of [...shopCache.keys()]) {
    if (!keep.has(id)) shopCache.delete(id);
  }
}

/** 目前仍留在快取裡的店面關卡 ID（供單元測試檢查） */
export function cachedShopIds(): string[] {
  return [...shopCache.keys()];
}

/** 共用桌椅、客人是否仍在快取中（供單元測試檢查） */
export function hasSharedCache(): boolean {
  return sharedParts !== null;
}

/**
 * 只把這一關的店面檔抓進瀏覽器快取，不解開、不佔記憶體：結算時先抓下一關。
 */
export async function preloadShop(id: string): Promise<void> {
  const single = SINGLE_SCREEN_SHOPS[id];
  const spec = single ?? TWO_SCREEN_SHOPS[id];
  if (!spec) return;
  const urls = [spec.url, diningUrl, guestsUrl, single ? toolsUrl : tablesUrl];
  await Promise.all(
    urls.map(async (url) => {
      const response = await fetch(url, { priority: 'low' });
      await response.arrayBuffer();
    }),
  );
}

/** 這一關的新店面。地圖和店面對不起來就不用，免得牆蓋在走道上 */
export async function loadTheme(
  base: Kit,
  level: LevelDef,
  step: (done: number, total: number) => void = () => {},
): Promise<Theme | null> {
  // 進度只算模型檔：抓完幾個就報幾個
  let done = 0;
  const total = 4;
  const count = <T>(files: number, loading: Promise<T>): Promise<T> =>
    loading.then((value) => {
      done += files;
      step(done, total);
      return value;
    });
  step(done, total);
  if (Object.hasOwn(SINGLE_SCREEN_SHOPS, level.id)) {
    const [[hall, guest], tool, shop] = await Promise.all([
      count(2, loadShared()),
      count(1, loadTools()),
      count(1, loadShop(level.id, SINGLE_SCREEN_SHOPS[level.id]!)),
    ]);
    if (!shop.plan || shop.plan.map.join('\n') !== level.map.join('\n')) return null;
    return new Theme(base, level.id, shop.plan, {
      shop: { parts: shop.parts, book: shop.book },
      tools: { parts: tool, book: tools as unknown as Book },
      dining: { parts: hall, book: dining as unknown as Book },
      guests: { parts: guest, book: guests as unknown as GuestBook },
    });
  }
  if (!Object.hasOwn(TWO_SCREEN_SHOPS, level.id)) return null;
  const [[hall, guest], table, shop] = await Promise.all([
    count(2, loadShared()),
    count(1, loadTables()),
    count(1, loadShop(level.id, TWO_SCREEN_SHOPS[level.id]!)),
  ]);
  if (!shop.plan || shop.plan.map.join('\n') !== level.map.join('\n')) return null;
  return new Theme(base, level.id, shop.plan, {
    shop: { parts: shop.parts, book: shop.book },
    dining: { parts: hall, book: dining as unknown as Book },
    tables: table,
    guests: { parts: guest, book: guests as unknown as GuestBook },
  });
}
