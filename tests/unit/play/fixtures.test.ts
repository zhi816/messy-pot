/**
 * 備料箱、補貨檯、飲料機、食材箱要看得出裡面是什麼（問題 81）。
 * 這裡守的是結構：同一箱貨到哪裡都是同一個模型、每種飲料有自己的機器、
 * 不和店面裡已經擺好的機器重疊、正面不背對鏡頭、面數不超支。好不好認只能看畫面。
 */
import { readdirSync, readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it } from 'vitest';
import dolls from '../../../assets/glb/characters/dolls.json' with { type: 'json' };
import dining from '../../../assets/glb/dining/dining.json' with { type: 'json' };
import guests from '../../../assets/glb/guests/guests.json' with { type: 'json' };
import foods from '../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import manifest from '../../../assets/glb/manifest.json' with { type: 'json' };
import { partSteps } from '../../../src/client/play/model/hud.ts';
import { partPic, toolPic } from '../../../src/client/play/model/pictures.ts';
import { facing } from '../../../src/client/play/model/seats.ts';
import { worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import { Cast, type DollBook } from '../../../src/client/play/scene/cast.ts';
import {
  assembleMat,
  binShape,
  choppingBoard,
  coolerCabinet,
  dispenserShape,
  restockShape,
  scooterShape,
  stoveTrim,
  supplyRack,
} from '../../../src/client/play/scene/fixtures.ts';
import { foodShape } from '../../../src/client/play/scene/food.ts';
import { type FoodBook, Kit, type Manifest, type Part } from '../../../src/client/play/scene/kit.ts';
import { binOnCrate, toolShape } from '../../../src/client/play/scene/kitchen.ts';
import { put, type Shape } from '../../../src/client/play/scene/shape.ts';
import {
  type Book,
  type ShopPlan,
  type Sources,
  Theme,
  withShopPropRepairs,
} from '../../../src/client/play/scene/theme-model.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

const read = async (path: string): Promise<Part[]> => {
  const file = readFileSync(new URL(`../../../assets/glb/${path}`, import.meta.url));
  const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
  return partsOf((await glbLoader().parseAsync(data, '')).scene);
};
const book = <T>(path: string): T =>
  JSON.parse(readFileSync(new URL(`../../../assets/glb/${path}`, import.meta.url), 'utf8')) as T;

const tris = (s: Shape) => s.i.length / 3;
const stations = LEVELS.flatMap((l) => parseLevel(l).stations.map((s) => ({ level: l.id, s })));
const restockItems = [...new Set(stations.flatMap(({ s }) => (s.stock ? [s.stock.item] : [])))];
const drinkItems = [
  ...new Set(stations.flatMap(({ s }) => (s.kind === 'dispenser' ? [(s.stock?.item ?? s.item)!] : []))),
];
/** 店面模型裡本來就擺好機器的品項 */
const BAKED = ['cola', 'ice-cream'];
/** 堆幾顆食材看不出是什麼的：要有自己的擺法 */
const BINS = [
  'wonton',
  'rice',
  'egg',
  'crepe-skin',
  'toast',
  'radish-cake',
  'mozzarella',
  'dough',
  'braised-egg',
  'pork-floss',
  'lettuce',
  'braised-pork',
];

describe('同一箱貨到哪裡都是同一個東西', () => {
  let kit: Kit;
  beforeAll(async () => {
    const [kitchen, items, chef, f, c] = await Promise.all(
      [
        'kitchen/kitchen-kit-lite.glb',
        'ingredients/items.glb',
        'guests/old-guests.glb',
        'ingredients/foods-lite.glb',
        'characters/dolls-lite.glb',
      ].map(read),
    );
    kit = new Kit([
      kitchen!,
      items!,
      chef!,
      manifest as unknown as Manifest,
      { parts: f!, book: foods as unknown as FoodBook },
      new Cast({ parts: c!, book: dolls as unknown as DollBook }),
    ]);
  });

  it('要補的每一種貨都有自己的箱子，不是同一個紙箱換顏色', () => {
    expect(restockItems).toEqual(
      expect.arrayContaining(['cucumber-salad', 'winter-melon-tea', 'century-egg-tofu']),
    );
    const carton = restockShape('沒有模型的品項').p.join();
    const seen = new Set<string>();
    for (const item of restockItems) seen.add(restockShape(item).p.join());
    expect(seen.has(carton)).toBe(false);
    expect(seen.size).toBe(restockItems.length);
  });

  it('手上／檯面上的、補貨檯上的、冷藏櫃上的是同一個模型', () => {
    const none = '沒有模型的品項';
    for (const item of restockItems) {
      expect(foodShape(kit, `box:${item}`).p.join(), item).toBe(restockShape(item).p.join());
      // 補貨檯放兩箱、冷藏櫃放一箱：換掉箱子，多出來的頂點剛好是那幾箱的差
      const more = restockShape(item).p.length - restockShape(none).p.length;
      expect(supplyRack(item).p.length - supplyRack(none).p.length, item).toBe(more * 2);
      expect(coolerCabinet(item).p.length - coolerCabinet(none).p.length, item).toBe(more);
    }
  });

  it('每種飲料的機器和食譜小圖都不一樣', () => {
    expect(drinkItems).toEqual(expect.arrayContaining(['winter-melon-tea', 'soy-milk', 'black-tea', 'cola']));
    const icons = new Set(
      drinkItems.map((item) => toolShape(kit, item === 'cola' ? '飲料機' : `飲料機:${item}`).p.join()),
    );
    expect(icons.size).toBe(drinkItems.length);
    for (const item of ['winter-melon-tea', 'soy-milk', 'black-tea']) {
      expect(dispenserShape(item), item).not.toBeNull();
      expect(partPic(partSteps(item)[0]!)).toBe(toolPic(`飲料機:${item}`));
    }
    expect(partPic(partSteps('cola')[0]!)).toBe(toolPic('飲料機'));
  });

  it('認不出來的食材有專屬的擺法，放得進木箱', () => {
    for (const item of BINS) {
      const bin = binShape(item)!;
      expect(bin, item).not.toBeNull();
      for (let k = 0; k < bin.p.length; k += 3) {
        expect(Math.abs(bin.p[k]!), item).toBeLessThanOrEqual(0.31);
        expect(Math.abs(bin.p[k + 2]!), item).toBeLessThanOrEqual(0.29);
      }
    }
  });
});

describe('店面裡的飲料機', () => {
  const shops = readdirSync(new URL('../../../assets/glb/shops/', import.meta.url))
    .filter((f) => /^\d-\d\.json$/.test(f))
    .map((f) => f.slice(0, -5));

  // 可樂機、冰淇淋機靠店面模型、其他飲料靠程式疊上去。哪天店面模型改了，這裡會先抓到重疊或空檯面
  it('可樂和冰淇淋的機器在店面模型裡，其他飲料的位置是空的', async () => {
    let seen = 0;
    for (const id of shops) {
      const level = levelById(id)!;
      const map = parseLevel(level);
      const spots = map.stations.filter((s) => s.kind === 'dispenser');
      if (spots.length === 0) continue;
      const parts = withShopPropRepairs(id, await read(`shops/${id}-lite.glb`), book(`shops/${id}.json`));
      for (const s of spots) {
        const [cx, cz] = [worldX(map.grid.w, s.x), worldZ(map.grid.h, s.y)];
        let n = 0;
        for (const part of parts) {
          for (let v = 0; v < part.p.length; v += 3) {
            const near = Math.abs(part.p[v]! - cx) < 0.3 && Math.abs(part.p[v + 2]! - cz) < 0.3;
            if (near && part.p[v + 1]! > 0.53 && part.p[v + 1]! < 1.15) n++;
          }
        }
        const item = (s.stock?.item ?? s.item)!;
        if (BAKED.includes(item)) expect(n, `${id} ${item}`).toBeGreaterThan(200);
        else expect(n, `${id} ${item}`).toBeLessThan(50);
        seen++;
      }
    }
    expect(seen).toBeGreaterThan(20);
  });

  it('正面（杯子和滴水盤）朝拿的人那一側（問題 109）', async () => {
    const { map, zones } = await themed('2-5');
    const spots = map.stations.filter((s) => s.kind === 'dispenser');
    expect(spots.length).toBe(2);
    for (const s of spots) {
      // 2-5 這兩台的人在後面拿：整台轉過去的模型要在店裡
      const item = (s.stock?.item ?? s.item)!;
      const yaw = facing(map, s.x, s.y);
      expect(Math.abs(yaw), item).toBeCloseTo(Math.PI);
      expect(
        missing(zones, dispenserShape(item)!, worldX(map.grid.w, s.x), worldZ(map.grid.h, s.y), yaw),
        item,
      ).toBe(0);
    }
  });
});

type Zones = readonly { still: Shape }[];

/** 某個模型照 yaw 轉好擺在 (x, z) 之後，有幾個頂點在組好的店裡找不到 */
function missing(zones: Zones, shape: Shape, x: number, z: number, yaw = 0): number {
  const key = (p: Float32Array, k: number) => `${p[k]},${p[k + 1]},${p[k + 2]}`;
  const seen = new Set<string>();
  for (const { still } of zones) for (let k = 0; k < still.p.length; k += 3) seen.add(key(still.p, k));
  const placed = put(shape, { x, z, ry: yaw });
  let n = 0;
  for (let k = 0; k < placed.p.length; k += 3) if (!seen.has(key(placed.p, k))) n++;
  return n;
}

/** 和遊戲裡一樣，把一間新店面組起來。4-x 是單畫面版型，多吃一份共用廚具 tools.glb */
async function themed(id: string) {
  const level = levelById(id)!;
  const map = parseLevel(level);
  const shop = book<Book & { shops: Record<string, ShopPlan> }>(`shops/${id}.json`);
  const [kitchen, items, chef, f, c, d, g, tables, parts] = await Promise.all(
    [
      'kitchen/kitchen-kit-lite.glb',
      'ingredients/items.glb',
      'guests/old-guests.glb',
      'ingredients/foods-lite.glb',
      'characters/dolls-lite.glb',
      'dining/dining-lite.glb',
      'guests/guests-lite.glb',
      'shops/tables-lite.glb',
      `shops/${id}-lite.glb`,
    ].map(read),
  );
  const tools = id.startsWith('4')
    ? { parts: await read('shops/tools.glb'), book: book('shops/tools.json') }
    : null;
  const kit = new Kit([
    kitchen!,
    items!,
    chef!,
    manifest as unknown as Manifest,
    { parts: f!, book: foods as unknown as FoodBook },
    new Cast({ parts: c!, book: dolls as unknown as DollBook }),
  ]);
  const theme = new Theme(kit, level.id, shop.shops[level.id]!, {
    shop: { parts: parts!, book: shop },
    dining: { parts: d!, book: dining },
    ...(tools ? { tools } : { tables: { parts: tables!, book: book('shops/tables.json') } }),
    guests: { parts: g!, book: guests },
  } as unknown as Sources);
  return { map, zones: theme.build(level, map).zones };
}

describe('店面裡實際擺出來的就是這些模型', () => {
  it('飲料機、補貨檯、冷藏櫃、認不出來的食材箱、爐台配件、砧板', async () => {
    const seen = new Set<string>();
    for (const id of ['1-2', '1-5', '2-4']) {
      const { map, zones } = await themed(id);
      for (const s of map.stations) {
        const item = s.stock?.item ?? s.item;
        const want = ((): Shape | null => {
          if (s.kind === 'dispenser') return dispenserShape(item);
          if (s.kind === 'supply') return supplyRack(s.stock?.item, s.stock?.pairIdx ?? 1);
          if (s.kind === 'cooler') return coolerCabinet(item, s.stock?.pairIdx ?? 0);
          if (s.kind === 'box') {
            const bin = binShape(s.item!);
            return bin && binOnCrate(bin);
          }
          if (s.kind === 'board') return choppingBoard();
          if (s.kind === 'stove' && ['boil', 'stirfry', 'grill', 'fry'].includes(s.item!))
            return stoveTrim(s.item!);
          return null;
        })();
        if (!want) continue;
        const [cx, cz] = [worldX(map.grid.w, s.x), worldZ(map.grid.h, s.y)];
        const yaw = facing(map, s.x, s.y);
        expect(missing(zones, want, cx, cz, yaw), `${id} ${s.kind} ${item ?? ''}`).toBe(0);
        seen.add(s.kind);
      }
    }
    expect([...seen].sort()).toEqual(['board', 'box', 'cooler', 'dispenser', 'stove', 'supply']);
  });

  it('店面模型裡已經有冰淇淋機的關卡，不再疊一台上去', async () => {
    const { map, zones } = await themed('4-4');
    const s = map.stations.find((s) => s.kind === 'dispenser' && s.item === 'ice-cream')!;
    const machine = dispenserShape('ice-cream')!;
    const [cx, cz] = [worldX(map.grid.w, s.x), worldZ(map.grid.h, s.y)];
    expect(missing(zones, machine, cx, cz)).toBeGreaterThan(machine.p.length / 6);
  });
});

describe('面數和面的方向', () => {
  const all: [string, Shape, number][] = [
    ...restockItems.flatMap((i): [string, Shape, number][] => [
      [`補貨箱 ${i}`, restockShape(i), 1500],
      [`補貨檯 ${i}`, supplyRack(i), 3000],
      [`冷藏櫃 ${i}`, coolerCabinet(i), 2000],
    ]),
    ...['winter-melon-tea', 'soy-milk', 'black-tea', 'ice-cream'].map((i): [string, Shape, number] => [
      `飲料機 ${i}`,
      dispenserShape(i)!,
      2500,
    ]),
    ...BINS.map((i): [string, Shape, number] => [`食材箱 ${i}`, binShape(i)!, 2200]),
    ...['boil', 'stirfry', 'grill', 'fry'].map((i): [string, Shape, number] => [
      `爐 ${i}`,
      stoveTrim(i),
      800,
    ]),
    ['砧板', choppingBoard(), 600],
    ['組裝墊', assembleMat(), 1000],
    ['機車', scooterShape(), 900],
  ];

  // 合併成一塊畫，面數多一點就是每一格都多；改細節時超過上限要先想清楚
  it('每一格器材不超過上限', () => {
    for (const [name, shape, cap] of all) expect(tris(shape), name).toBeLessThanOrEqual(cap);
  });

  it('沒有翻面的三角形（翻面的面在畫面上是破洞）', () => {
    for (const [name, s] of all) {
      let bad = 0;
      for (let t = 0; t < s.i.length; t += 3) {
        const [a, b, c] = [s.i[t]!, s.i[t + 1]!, s.i[t + 2]!];
        const u = [0, 1, 2].map((k) => s.p[b * 3 + k]! - s.p[a * 3 + k]!);
        const v = [0, 1, 2].map((k) => s.p[c * 3 + k]! - s.p[a * 3 + k]!);
        const m = [
          u[1]! * v[2]! - u[2]! * v[1]!,
          u[2]! * v[0]! - u[0]! * v[2]!,
          u[0]! * v[1]! - u[1]! * v[0]!,
        ];
        if (Math.hypot(...m) < 1e-7) continue;
        const dot = m.reduce(
          (sum, x, k) => sum + x * (s.n[a * 3 + k]! + s.n[b * 3 + k]! + s.n[c * 3 + k]!),
          0,
        );
        if (dot < 0) bad++;
      }
      expect(bad, name).toBe(0);
    }
  });
});
