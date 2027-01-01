import { signal } from '@preact/signals';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { lessonStep } from '../../../src/client/play/model/lessons.ts';
import {
  nearestStand,
  type ScreenLayout,
  screenOfPoint,
  shownRect,
  tapInScreen,
} from '../../../src/client/play/model/screens.ts';
import { tableSeatInfos } from '../../../src/client/play/model/seating.ts';
import { guestStation } from '../../../src/client/play/model/takeaway.ts';
import {
  type Point,
  project,
  SHOP_LEVELS,
  type View,
  worldX,
  worldZ,
} from '../../../src/client/play/model/view.ts';
import { Director } from '../../../src/client/play/scene/director.ts';
import { SHOP_THUMBS } from '../../../src/client/play/scene/shop-thumbs.ts';
import { cellX, cellY } from '../../../src/shared/grid.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { isSoon } from '../../../src/shared/levels/release.ts';
import { Terrain } from '../../../src/shared/levels/terrain.ts';
import type { LevelDef } from '../../../src/shared/levels/types.ts';
import type { Look } from '../../../src/shared/look.ts';
import type { GameEvent } from '../../../src/shared/protocol.ts';
import { besideTable, pickupCell, tableStandCell } from '../../../src/shared/sim/escort.ts';
import { Game } from '../../../src/shared/sim/game.ts';
import type { OrderWire } from '../../../src/shared/sim/types.ts';
import { chefAt, pickUp } from '../../helpers/escort.ts';

/**
 * 模型層的函式各自有測試，但畫面有沒有「真的去用它」以前沒人守：
 * 把 director.ts 裡的接線拿掉，單元測試照樣全過。這裡跑真的 Director，只把 WebGL 和畫布換掉。
 */
const fake = vi.hoisted(() => ({
  views: [] as { dress: ReturnType<typeof vi.fn>; tapped: ReturnType<typeof vi.fn> }[],
  /** 假 Overlay 回答「手指點到什麼」 */
  hit: { hostGroup: null as number | null, seatPrompt: null as number | null, bubble: null as string | null },
}));

vi.mock('../../../src/client/play/scene/assets.ts', () => ({ loadKit: async () => ({}) }));
vi.mock('../../../src/client/play/scene/stage.ts', () => ({
  Stage: class {
    look() {}
  },
}));
vi.mock('../../../src/client/play/scene/overlay.ts', () => ({
  Overlay: class {
    icons = new Map();
    clear() {}
    emote() {}
    float() {}
    hitAlert() {
      return false;
    }
    hitHostGroup() {
      return fake.hit.hostGroup;
    }
    // 0.1.6.3（問題 85、89）的點擊判定
    hitSeatPrompt() {
      return fake.hit.seatPrompt;
    }
    hitBubble() {
      return fake.hit.bubble;
    }
  },
}));
vi.mock('../../../src/client/play/scene/play-view.ts', () => ({
  podium: () => ({}),
  PlayView: class {
    zoned = false;
    theme: unknown;
    dress = vi.fn();
    tapped = vi.fn();
    constructor(
      _stage: unknown,
      _kit: unknown,
      readonly level: LevelDef,
      readonly map: unknown,
      theme: unknown,
    ) {
      this.theme = theme;
      fake.views.push(this);
    }
    showZone() {}
    fit() {}
    dispose() {}
    openDoor() {}
    chef() {
      return undefined;
    }
  },
}));
vi.mock('../../../src/client/play/scene/theme.ts', () => ({
  loadTheme: async () => ({}),
  releaseOtherShops: () => {},
  preloadShop: async () => {},
}));

beforeEach(() => {
  fake.views.length = 0;
  fake.hit = { hostGroup: null, seatPrompt: null, bubble: null };
  vi.stubGlobal('requestAnimationFrame', () => 0);
  vi.stubGlobal(
    'Image',
    class {
      src = '';
    },
  );
});

const SIZES = [
  [667, 325],
  [844, 390],
] as const;

function make() {
  const audio = { emote: vi.fn(), event: vi.fn(), ambience: vi.fn() };
  const element = (w: number, h: number) =>
    ({ clientWidth: w, clientHeight: h, dataset: {}, classList: { toggle: () => {} } }) as never;
  return {
    audio,
    director: (w = 667, h = 325) => new Director(element(w, h), element(w, h), audio as never),
  };
}

function session(level: LevelDef, entities = new Map<string, unknown>(), look: Look = { who: 1 }) {
  const map = new Terrain(level).map;
  const on: { event?: (e: GameEvent) => void; emote?: (seat: number, id: number) => void } = {};
  const chefs: { seat: number; x: number; y: number; moving: boolean }[] = [];
  return {
    on,
    standing: chefs,
    map: signal(map),
    me: signal(0),
    link: signal('online'),
    room: signal({ seats: [{ i: 0, look }] }),
    entities,
    tick: () => 0,
    chefs: () => chefs,
    moveTo: vi.fn(),
    interact: vi.fn(),
    seatGroup: vi.fn(),
    lead: vi.fn(),
    onEvent: (f: (e: GameEvent) => void) => {
      on.event = f;
      return () => {};
    },
    onEmote: (f: (seat: number, id: number) => void) => {
      on.emote = f;
      return () => {};
    },
  };
}

/** 走進廚房，等店面載好、畫面露出來 */
async function enter(id: string, w: number, h: number, s = session(levelById(id)!)) {
  const level = levelById(id)!;
  const made = make();
  const director = made.director(w, h);
  const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
  director.show({
    kind: 'kitchen',
    session: s as never,
    level,
    u,
    safe: { top: 0, right: 0, bottom: 0, left: 0 },
  });
  await vi.waitFor(() => expect(fake.views).toHaveLength(1));
  director.kitchenReady.value = true;
  const inside = director as unknown as { view: View; layout: ScreenLayout; screenIndex: number };
  return { ...made, director, session: s, level, inside, play: fake.views[0]! };
}

const floorAt = (view: View, layout: ScreenLayout, cell: number): Point => {
  const { grid } = layout.map;
  return project(view, worldX(grid.w, cellX(grid, cell)), 0, worldZ(grid.h, cellY(grid, cell)));
};

describe('手指點下去，Director 真的照模型的結果送指令', () => {
  it.each(['1-4', '2-5'].flatMap((id) => SIZES.map(([w, h]) => [id, w, h] as const)))(
    '%s %i×%i：另一區看得到的地板，點了就走過去（問題 84）',
    async (id, w, h) => {
      const k = await enter(id, w, h);
      const { view, layout, screenIndex } = k.inside;
      const { grid } = layout.map;
      const shown = shownRect(layout, screenIndex, false);
      let seen = 0;
      for (let c = 0; c < grid.walk.length; c++) {
        if (grid.walk[c] !== 1 || layout.matSet.has(c)) continue;
        if (screenOfPoint(layout, cellX(grid, c), cellY(grid, c)) === screenIndex) continue;
        const at = floorAt(view, layout, c);
        const hit = tapInScreen(view, layout, screenIndex, at, shown);
        if (hit?.do !== 'move' || hit.cell !== c) continue;
        seen++;
        k.session.moveTo.mockClear();
        expect(k.director.tap(at), `格 ${c}`).toBe(true);
        expect(k.session.moveTo, `格 ${c}`).toHaveBeenLastCalledWith(c);
      }
      expect(seen).toBeGreaterThan(3);
    },
  );

  it.each(['1-1', '1-4', '4-1', '5-2'].flatMap((id) => SIZES.map(([w, h]) => [id, w, h] as const)))(
    '%s %i×%i：點到牆或店外，走到最近能站的格子；本來就站在那裡就不重送（問題 79）',
    async (id, w, h) => {
      const k = await enter(id, w, h);
      const { view, layout, screenIndex } = k.inside;
      const { grid } = layout.map;
      const shown = shownRect(layout, screenIndex, false);
      const blank: { at: Point; cell: number }[] = [];
      for (let x = 10; x < w; x += 40)
        for (let y = 10; y < h; y += 40) {
          if (tapInScreen(view, layout, screenIndex, { x, y }, shown)) continue;
          const cell = nearestStand(view, layout, { x, y }, shown);
          if (cell !== null) blank.push({ at: { x, y }, cell });
        }
      expect(blank.length).toBeGreaterThan(5);
      for (const { at, cell } of blank) {
        k.session.moveTo.mockClear();
        expect(k.director.tap(at), `${at.x},${at.y}`).toBe(true);
        expect(k.session.moveTo, `${at.x},${at.y}`).toHaveBeenLastCalledWith(cell);
      }
      const { at, cell } = blank[0]!;
      k.session.standing.push({ seat: 0, x: cellX(grid, cell), y: cellY(grid, cell), moving: false });
      k.session.moveTo.mockClear();
      expect(k.director.tap(at)).toBe(true);
      expect(k.session.moveTo).not.toHaveBeenCalled();
    },
  );
});

describe('教學步驟由 Director 交給畫面（問題 83）', () => {
  it('1-4 有客人候位時教帶位；自己帶過一次就不再教', async () => {
    const level = levelById('1-4')!;
    const game = new Game(level, 1);
    game.addChef(0);
    const now = () => new Map<string, unknown>(Object.entries(game.entities()));
    const step = (entities: Map<string, unknown>) =>
      lessonStep({
        entities: entities as never,
        level,
        map: game.map,
        me: 0,
        learned: new Set(),
      });
    for (let t = 0; t < 2000 && step(now())?.key !== 'seat'; t++) game.step();
    const expected = step(now());
    expect(expected?.key).toBe('seat');
    const k = await enter('1-4', 667, 325, session(level, now()));
    expect(k.director.lesson()).toEqual(expected);
    k.session.on.event!({ e: 'seat', seat: 0 } as GameEvent);
    expect(k.director.lesson()?.key).not.toBe('seat');
  });
});

describe('進廚房時照房間裡選的造型和聲音', () => {
  it('每個人穿自己選的造型，不是照座位號（問題 7）', async () => {
    const s = session(levelById('4-1')!, new Map(), { who: 5 });
    const k = await enter('4-1', 667, 325, s);
    expect(k.play.dress).toHaveBeenCalledWith(0, { who: 5 });
  });

  it('隊友喊話：用他那個角色的聲音唸那一句（問題 9、10）', async () => {
    const s = session(levelById('4-1')!, new Map(), { who: 6 });
    const k = await enter('4-1', 667, 325, s);
    k.session.on.emote!(0, 2);
    expect(k.audio.emote).toHaveBeenCalledWith(2, 6);
  });
});

describe('新店面的縮圖和下載狀態', () => {
  const open = LEVELS.map((l) => l.id).filter((id) => !isSoon(id));

  it('每個開放的關卡都有自己重做過的店面，不是簡單畫面（問題 15）', () => {
    expect(open.filter((id) => !SHOP_LEVELS.has(id))).toEqual([]);
  });

  it('一開網頁，每間新店面的縮圖就是那間店的照片，不再拍舊藍色廚房蓋掉（問題 25）', () => {
    const director = make().director();
    const queued = () => (director as unknown as { queue: { size: number } }).queue.size;
    for (const id of SHOP_LEVELS) {
      expect(SHOP_THUMBS[id], id).toBeTruthy();
      expect(director.icons.peek().get(`scene:${id}`)?.url, id).toBe(SHOP_THUMBS[id]);
    }
    director.want([...SHOP_LEVELS].map((id) => `scene:${id}`));
    expect(queued()).toBe(0);
  });

  it('店面還沒下載好是「載入中」，介面才不會讓人看到舊場景（問題 32）', async () => {
    const director = make().director();
    for (const id of open) expect(director.shopState(id), id).toBe('loading');
    director.prepare('4-1');
    expect(director.shopState('4-1')).toBe('loading');
    await vi.waitFor(() => expect(director.shopState('4-1')).toBe('ready'));
  });
});

describe('帶位：點客人、點桌子（問題 85）', () => {
  /** 1-4 開到有客人候位 */
  function waiting() {
    const level = levelById('1-4')!;
    const game = new Game(level, 1);
    game.addChef(0);
    const host = () => Object.entries(game.entities()).find(([k]) => /^h\d+$/.test(k));
    for (let t = 0; t < 4000 && !host(); t++) game.step();
    const group = host()![1] as unknown as { gid: number; sz: number; slot: number };
    return { level, game, group };
  }
  const now = (game: Game) => new Map<string, unknown>(Object.entries(game.entities()));
  const chefOf = (game: Game) => ({ seat: 0, ...chefAt(game, 0), moving: false });

  it('點候位客人：走過去接，伺服器收到「我要帶這一組」', async () => {
    const { level, game, group } = waiting();
    const s = session(level, now(game));
    s.standing.push(chefOf(game));
    const k = await enter('1-4', 667, 325, s);
    fake.hit.hostGroup = group.gid;
    expect(k.director.tap({ x: 1, y: 1 })).toBe(true);
    expect(s.lead).toHaveBeenLastCalledWith(group.gid, true);
    const host = level.seating!.host![group.slot]!;
    expect(s.moveTo).toHaveBeenLastCalledWith(pickupCell(k.inside.layout.map, chefOf(game), host));
  });

  it('帶著客人點空桌：遠的先走過去，到桌邊或按「帶到這裡」才入座', async () => {
    const { level, game, group } = waiting();
    expect(pickUp(game, 0, group.gid)).toBe(true);
    const s = session(level, now(game));
    s.standing.push(chefOf(game));
    const k = await enter('1-4', 667, 325, s);
    const { view, layout, screenIndex } = k.inside;
    const { grid } = layout.map;
    const free = tableSeatInfos(level, layout.map, s.entities as never, group.sz).filter(
      (i) => i.status === 'free',
    );
    const far = free.find((i) => !besideTable(layout.map, chefAt(game, 0).x, chefAt(game, 0).y, i.tid))!;
    // 找一個一般點擊會認成「這張桌子」的畫面點
    let at: Point | null = null;
    for (let x = 0; x < 667 && !at; x += 4)
      for (let y = 0; y < 325 && !at; y += 4) {
        const hit = tapInScreen(view, layout, screenIndex, { x, y }, shownRect(layout, screenIndex, false));
        if (hit?.do === 'use' && hit.station.table === far.tid) at = { x, y };
      }
    expect(at, `桌 ${far.tid}`).toBeTruthy();
    const stand = tableStandCell(layout.map, chefAt(game, 0), far.tid)!;
    k.director.tap(at!);
    expect(s.seatGroup).not.toHaveBeenCalled();
    expect(s.moveTo).toHaveBeenLastCalledWith(stand);
    // 走到桌邊
    s.standing[0] = { seat: 0, x: cellX(grid, stand), y: cellY(grid, stand), moving: false };
    k.director.tap(at!);
    expect(s.seatGroup).toHaveBeenLastCalledWith(group.gid, far.tid);
    s.seatGroup.mockClear();
    fake.hit.seatPrompt = far.tid;
    k.director.tap({ x: 1, y: 1 });
    expect(s.seatGroup).toHaveBeenLastCalledWith(group.gid, far.tid);
  });
});

describe('點外帶客人和泡泡（問題 86、89）', () => {
  function takeout(id: string, want: (o: OrderWire) => boolean) {
    const level = levelById(id)!;
    const game = new Game(level, 1);
    game.addChef(0);
    const find = () =>
      Object.entries(game.entities()).find(([k, v]) => k[0] === 'o' && want(v as unknown as OrderWire));
    for (let t = 0; t < 6000 && !find(); t++) game.step();
    const [key, order] = find()!;
    return {
      level,
      key,
      order: order as unknown as OrderWire,
      entities: new Map<string, unknown>(Object.entries(game.entities())),
    };
  }

  it.each(SIZES)('2-1 %i×%i：點排隊客人的身體，走去出餐口', async (w, h) => {
    const t = takeout('2-1', (o) => o.stand !== undefined && !o.at);
    const s = session(t.level, t.entities);
    const k = await enter('2-1', w, h, s);
    const { view, layout } = k.inside;
    const [gx, gy] = t.level.stand![t.order.stand!]!;
    const head = project(view, worldX(layout.map.grid.w, gx), 0.9, worldZ(layout.map.grid.h, gy));
    expect(k.director.tap(head)).toBe(true);
    expect(s.interact).toHaveBeenLastCalledWith(guestStation(t.level, layout.map, t.order));
    expect(s.moveTo).not.toHaveBeenCalled();
  });

  it('2-3 點路邊機車的泡泡：走去那一格停靠格', async () => {
    const t = takeout('2-3', (o) => Boolean(o.curb));
    const s = session(t.level, t.entities);
    const k = await enter('2-3', 667, 325, s);
    fake.hit.bubble = t.key;
    expect(k.director.tap({ x: 3, y: 3 })).toBe(true);
    expect(s.interact).toHaveBeenLastCalledWith(t.order.at);
  });
});
