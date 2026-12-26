import { readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it } from 'vitest';
import dolls from '../../../assets/glb/characters/dolls.json' with { type: 'json' };
import dining from '../../../assets/glb/dining/dining.json' with { type: 'json' };
import guests from '../../../assets/glb/guests/guests.json' with { type: 'json' };
import foods from '../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import manifest from '../../../assets/glb/manifest.json' with { type: 'json' };
import { menuOf, partSteps, toastOf } from '../../../src/client/play/model/hud.ts';
import { partPic, rawPic, toolPic } from '../../../src/client/play/model/pictures.ts';
import { TOP, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import { Cast, type DollBook } from '../../../src/client/play/scene/cast.ts';
import { type FoodBook, Kit, type Manifest, type Part } from '../../../src/client/play/scene/kit.ts';
import { buildKitchen, toolShape } from '../../../src/client/play/scene/kitchen.ts';
import type { Shape } from '../../../src/client/play/scene/shape.ts';
import { type Book, type ShopPlan, type Sources, Theme } from '../../../src/client/play/scene/theme-model.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import type { GameEvent } from '../../../src/shared/protocol.ts';
import { Bench } from '../../helpers/kitchen.ts';

const read = async (path: string): Promise<Part[]> => {
  const file = readFileSync(new URL(`../../../assets/glb/${path}`, import.meta.url));
  const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
  return partsOf((await glbLoader().parseAsync(data, '')).scene);
};

/** 這一格檯面上方，有多少頂點高出檯面一截 */
function above(shape: Shape, x: number, z: number): number {
  let n = 0;
  for (let k = 0; k < shape.p.length; k += 3) {
    const near = Math.abs(shape.p[k]! - x) < 0.25 && Math.abs(shape.p[k + 2]! - z) < 0.25;
    if (near && shape.p[k + 1]! > TOP + 0.08 && shape.p[k + 1]! < TOP + 0.4) n++;
  }
  return n;
}

describe('沾粉的地方看得出來（試玩問題 23）', () => {
  let kit: Kit;
  let dinerParts: Part[];
  let guestParts: Part[];
  let tableParts: Part[];
  beforeAll(async () => {
    const [kitchen, items, chef, f, c, d, g, tables] = await Promise.all(
      [
        'kitchen/kitchen-kit-lite.glb',
        'ingredients/items.glb',
        'guests/old-guests.glb',
        'ingredients/foods-lite.glb',
        'characters/dolls-lite.glb',
        'dining/dining-lite.glb',
        'guests/guests-lite.glb',
        'shops/tables-lite.glb',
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
    [dinerParts, guestParts, tableParts] = [d!, g!, tables!];
  });

  it('食譜上用到的每個步驟都有自己的小圖，不會拿砧板頂替', () => {
    const steps = new Set(LEVELS.flatMap(menuOf).flatMap((id) => partSteps(id).flatMap((p) => p.steps)));
    expect(steps).toContain('沾粉');
    const board = toolShape(kit, '切').p.join();
    for (const step of steps) if (step !== '切') expect(toolShape(kit, step).p.join(), step).not.toBe(board);
  });

  it('舊版店面的沾粉格上面有東西，不是一塊空檯面', () => {
    let seen = 0;
    for (const level of LEVELS) {
      const map = parseLevel(level);
      const spots = map.stations.filter((s) => s.kind === 'breading' && !s.mover);
      if (spots.length === 0) continue;
      const { still } = buildKitchen(kit, level, map);
      for (const s of spots) {
        seen++;
        expect(above(still, worldX(map.grid.w, s.x), worldZ(map.grid.h, s.y)), level.id).toBeGreaterThan(50);
      }
    }
    expect(seen).toBeGreaterThan(0);
  });

  it('新店面（5-5）的沾粉格也擺得出來', async () => {
    const level = levelById('5-5')!;
    const map = parseLevel(level);
    const book = JSON.parse(
      readFileSync(new URL('../../../assets/glb/shops/5-5.json', import.meta.url), 'utf8'),
    ) as Book & { shops: Record<string, ShopPlan> };
    const tables = JSON.parse(
      readFileSync(new URL('../../../assets/glb/shops/tables.json', import.meta.url), 'utf8'),
    ) as Book;
    const theme = new Theme(kit, level.id, book.shops[level.id]!, {
      shop: { parts: await read('shops/5-5-lite.glb'), book },
      dining: { parts: dinerParts, book: dining },
      tables: { parts: tableParts, book: tables },
      guests: { parts: guestParts, book: guests },
    } as unknown as Sources);
    const spots = map.stations.filter((s) => s.kind === 'breading');
    expect(spots.length).toBeGreaterThan(0);
    const { zones } = theme.build(level, map);
    for (const s of spots) {
      const [x, z] = [worldX(map.grid.w, s.x), worldZ(map.grid.h, s.y)];
      expect(Math.max(...zones.map((zone) => above(zone.still, x, z))), s.id).toBeGreaterThan(50);
    }
  });

  // 食譜的廚具小圖和店裡看到的要是同一樣東西（問題 35、36）
  it('「烤」是有高度的磚窯，不是煎台那塊平板', () => {
    const tall = (step: string) => Math.max(...toolShape(kit, step).p.filter((_, i) => i % 3 === 1));
    expect(toolShape(kit, '烤').p.join()).not.toBe(toolShape(kit, '煎').p.join());
    expect(tall('烤')).toBeGreaterThan(tall('煎') * 3);
  });

  it('可樂的做法畫出汽水機', () => {
    expect(partPic(partSteps('cola')[0]!)).toBe(toolPic('汽水機'));
    expect(partPic(partSteps('ice-cream')[0]!)).toBe(rawPic('ice-cream'));
  });
});

describe('差哪一步就說哪一步（試玩問題 23）', () => {
  const said = (events: GameEvent[]) =>
    events.filter((e) => e.e === 'nope').map((e) => toastOf(e, 0, () => ''));
  const bench = () => new Bench(levelById('5-2')!);

  it('炸雞腿沒沾粉就拿去炸、拿去切：先沾粉', () => {
    const b = bench();
    b.use(b.id('box', 'drumstick'));
    expect(said(b.use(b.id('stove', 'fry')))).toEqual(['先沾粉']);
    expect(said(b.use(b.id('board')))).toEqual(['先沾粉']);
    b.use(b.id('breading'));
    expect(b.hold()).toEqual({ t: 'food', p: 'drumstick^' });
    expect(said(b.use(b.id('stove', 'fry')))).toEqual([]);
  });

  it('蝦子沒切就拿去沾粉、拿去炸：先切；切好沒沾粉：先沾粉', () => {
    const b = bench();
    b.use(b.id('box', 'shrimp'));
    expect(said(b.use(b.id('stove', 'fry')))).toEqual(['先切一切']);
    expect(said(b.use(b.id('breading')))).toEqual(['先切一切']);
    b.use(b.id('board'));
    b.use(b.id('board'));
    expect(b.hold()).toEqual({ t: 'food', p: 'shrimp+' });
    expect(said(b.use(b.id('stove', 'fry')))).toEqual(['先沾粉']);
    expect(said(b.use(b.id('board')))).toEqual(['先沾粉']);
  });

  it('和炸鍋無關的料照舊說放不進去', () => {
    const b = bench();
    b.give({ t: 'food', p: 'drumstick^' });
    expect(said(b.use(b.id('breading')))).toEqual(['這個放不進去']);
  });
});
