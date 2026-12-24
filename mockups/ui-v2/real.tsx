/** @jsxImportSource preact */
import { isStand, placesOf } from '../../src/client/play/model/seats.ts';
import { effect, signal } from '@preact/signals';
import { render } from 'preact';
import { createAudio } from '../../src/client/audio/index.ts';
import type { ChefPose, LevelRecord, LinkState, Session } from '../../src/client/contract.ts';
import { createWebPlatform } from '../../src/client/platform/web.ts';
import { Director } from '../../src/client/play/scene/director.ts';
import { screen, watchScreen } from '../../src/client/play/screen.ts';
import { Store } from '../../src/client/play/store.ts';
import '../../src/client/play/styles.css';
import { App } from '../../src/client/play/ui/app.tsx';
import type { Json } from '../../src/shared/entities.ts';
import { LEVELS, levelById } from '../../src/shared/levels/index.ts';
import { type Look, parseLook } from '../../src/shared/look.ts';
import { type Motion, poseAt } from '../../src/shared/motion.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import type { Phase, RoomState } from '../../src/shared/protocol.ts';

/**
 * 真的遊戲介面，固定在同一個時刻：不連線，房間和廚房的狀態用 state/ 裡機器人打出來的那一局。
 * 同一份檔案放到修改前後的程式都能跑，所以對照圖比的是同一刻。
 */
const q = new URLSearchParams(location.search);
const show = q.get('screen') ?? 'play';
const id = q.get('level') ?? '1-4';
const crew = Number(q.get('crew') ?? 4);
const me = Number(q.get('me') ?? 1);
const states = import.meta.glob<{ shots: { tick: number; entities: Record<string, Json> }[] }>('./state/?-?-4.json', { import: 'default' });
const results = import.meta.glob<Record<string, never>>('./state/result-?-?.json', { import: 'default' });
const get = <T extends HTMLElement>(name: string) => document.getElementById(name) as T;

// 名字和造型都是測試用的，不寫進這台裝置
localStorage.clear();
const NAMES = (q.get('names') ?? '阿明,小宇,小美,阿華').split(',');
const looks: Look[] = [0, 1, 2, 3].map((k) => parseLook({ skin: k + 1, face: k, hair: k + 1, hairColor: k, hat: [0, 3, 5, 6][k], hatColor: k * 2, apron: k * 2, extra: k }));

const state = await states[`./state/${id}-4.json`]?.();
const snap = state?.shots[Number(q.get('at') ?? 0)];
const result = await results['./state/result-1-4.json']?.();
// ?bad：扣分的項目都有，一顆星都沒拿到
if (result && q.has('bad')) Object.assign(result, { score: 215, stars: 0, lines: { dishes: 260, tips: 15, left: 35, burnt: 10, late: 15 }, missed: 7, served: 11 });
const phase = ({ lobby: 'lobby', loading: 'loading', tip: 'loading', count: 'countdown', result: 'result' }[show] ?? 'playing') as Phase;
const now = 1_000_000;
/** 沒有 state/ 的關卡：當成開工一陣子了，「開工！」已經收起來 */
const now0 = 200;
const level = levelById(id)!;
const terrain = new Terrain(level);
const entities = new Map(Object.entries(snap?.entities ?? {}));
if (q.has('tense')) {
  const low = [...entities].filter(([k, v]) => k.startsWith('o') && !(v as { ask?: number }).ask).map(([k]) => k)[0];
  const o = low && (entities.get(low) as unknown as { d: number; n: number } | undefined);
  if (o) o.d = Math.round((snap?.tick ?? 0) + o.n * 0.2);
}

// ?full：客人坐滿、站滿，每個人都點最多道菜。&pay=stand2 讓那一位叫人結帳，&eat=2 讓前兩位正在吃
if (q.has('full')) {
  const { map } = terrain;
  const { w } = map.grid;
  for (const k of [...entities.keys()]) if (/^[osnp]/.test(k)) entities.delete(k);
  const most = Math.max(...level.cycle.map((o) => o.length));
  const menu = level.cycle.filter((o) => o.length === most);
  const eat = Number(q.get('eat') ?? 0);
  placesOf(level, map).forEach((p, k) => {
    const seat = isStand(p.id) ? { stand: Number(p.id.slice(5)) } : { at: p.id };
    if (p.id === q.get('pay')) return void entities.set('n', { id: 40 + k, at: p.id, ...seat, seat: Number(q.get('who') ?? 2), k: now0, g: 200, pay: 80, tip: 20 } as unknown as Json);
    const r = menu[k % menu.length]!;
    if (!isStand(p.id) && k < eat) return void entities.set(p.id, { on: [...r], eat: 9e6 });
    const left = [0.9, 0.6, 0.4, 0.75, 0.15, 1, 0.5, 0.8][k % 8]!;
    entities.set(`o${40 + k}`, { r: [...r], got: 0, b: 0, d: (snap?.tick ?? now0) + Math.round(900 * left), n: 900, ...seat } as unknown as Json);
    if (!isStand(p.id) && q.has('tip')) entities.set(p.id, { tip: { pay: 10, d: 9e6 } });
  });
  // &shut=2：最後兩張椅子沒開放（人少的時候）
  for (const p of placesOf(level, map).filter((x) => !isStand(x.id)).slice(-Number(q.get('shut') ?? 0) || 99)) {
    entities.delete(`o${40 + placesOf(level, map).findIndex((x) => x.id === p.id)}`);
    entities.set(p.id, { off: 1 });
  }
  map.spawns.forEach((c, k) => {
    if (k < crew && !entities.has(`c${k}`)) entities.set(`c${k}`, { x: (c % w) * 256, y: Math.floor(c / w) * 256, f: 0 } as unknown as Json);
  });
  if (!entities.has('g')) entities.set('g', { score: 120, end: 3000, len: 3600, marks: [100, 200, 300], served: 3, missed: 0 } as unknown as Json);
}

// 中途才來的人不在廚房裡，客人也不會叫他
if (show === 'wait') entities.delete(`c${me}`);

const room = signal<RoomState>({
  code: 'K7M4',
  phase,
  level: id,
  seats: NAMES.slice(0, crew).map((name, i) => ({
    i, name, look: looks[i]!, on: !(q.get('off') ?? '').split(',').includes(String(i)),
    ready: i === 0 || i === 2, loaded: i !== 3, ...(show === 'wait' && i === me ? { wait: true } : {}),
  })),
  host: Number(q.get('host') ?? me),
  pause: show === 'pause' ? { why: 'user', seats: [2] } : null,
  crew,
  unlocked: LEVELS.slice(0, Number(q.get('open') ?? 8)).map((l) => l.id),
  ...(phase === 'countdown' ? { startAt: now + Number(q.get('left') ?? 2400) } : {}),
  ...(phase === 'result' && result ? { result: { ...(result as object), run: 'x', save: 'saved', best: { [me]: { better: !q.has('bad'), old: { stars: 1, score: 520 } } } } as never } : {}),
});
const poses: ChefPose[] = [...entities].filter(([k]) => /^c\d$/.test(k)).map(([k, v]) => {
  const c = v as { x: number; y: number; f: number; w?: Motion['w'] };
  const at = poseAt({ x: c.x, y: c.y, f: c.f, w: c.w ?? null } as Motion, snap?.tick ?? now0);
  return { seat: Number(k[1]), ...at, x: at.x / 256, y: at.y / 256 };
});
const nothing = () => {};
const session: Session = {
  link: signal<LinkState>((q.get('link') as LinkState) ?? 'online'),
  quality: signal({ rtt: 40, jitter: 4, level: 'good' as const }),
  // ?screen=enter：還沒進到房間（加 &off=1 是連不上）
  room: show === 'enter' ? signal(null) : room, me: signal(show === 'enter' ? -1 : me),
  error: signal(show === 'enter' && q.has('off') ? 'offline' : null),
  map: signal(phase === 'lobby' || show === 'tip' ? null : terrain.map), terrain: signal(phase === 'lobby' ? null : terrain),
  serverNow: () => now, tick: () => (show === 'go' || show === 'count' ? 5 : (snap?.tick ?? now0)), chefs: () => poses, entities,
  onEvent: () => nothing, onEmote: () => nothing,
  moveTo: nothing, interact: nothing, act: nothing, drop: nothing, setLook: nothing, ready: nothing, pick: nothing, start: nothing,
  loaded: nothing, pause: nothing, skipWait: nothing, quitLevel: nothing, again: nothing, kick: nothing, emote: nothing, leave: nothing,
};

watchScreen();
// 瀏海：?sl=59&sr=59&sb=21
const safe = { top: 0, right: Number(q.get('sr') ?? 0), bottom: Number(q.get('sb') ?? 0), left: Number(q.get('sl') ?? 0) };
screen.value = { ...screen.value, safe };
effect(() => {
  get('app').style.width = `${screen.value.w}px`;
  get('app').style.height = `${screen.value.h}px`;
});

// ?screen=invited：點朋友的連結進來
if (show === 'invited') history.replaceState(null, '', `/r/K7M4${location.search}`);
const platform = createWebPlatform({ api: () => new Promise(() => {}) });
platform.identity.update({ name: NAMES[me]!, look: looks[me]! });
const stars: Record<string, number> = { '1-1': 3, '1-2': 3, '1-3': 2, '1-4': 1, '1-5': 1, '2-1': 2 };
(platform.saves.records as unknown as { value: ReadonlyMap<string, LevelRecord> }).value = new Map(
  Object.entries(stars).map(([k, n]) => [k, { level: k, stars: n, score: 180 + n * 140, crew: 4, mates: [] }]),
);
if (q.has('fresh')) (platform.identity.named as unknown as { value: boolean }).value = false;
const audio = createAudio();
const store = new Store(platform, audio, new Director(get<HTMLCanvasElement>('stage'), get<HTMLCanvasElement>('paper'), audio), () => session);
if (q.has('model')) {
  // 模型還沒到：不畫角色
  const { director } = store;
  const draw = director.show.bind(director);
  director.show = (s) => draw(s.kind === 'chefs' ? { ...s, actors: [] } : s);
}
render(<App store={store} />, get('ui'));
if (show !== 'home' && show !== 'invited' && show !== 'look') store.join('K7M4', true);
if (show === 'look') store.sheet.value = 'look';
// 模型一直沒載完、載失敗的樣子：?model=loading、?model=failed
const model = q.get('model');
if (model) {
  effect(() => {
    if (store.director.state.value !== model) (store.director.state as unknown as { value: string }).value = model;
  });
  setTimeout(() => Object.assign(window, { done: true }), 3000);
}
Object.assign(window, { store });
// 結算的背景是剛剛那間廚房：先畫一下廚房，再換成結算
if (show === 'result') {
  const end = room.peek();
  room.value = { ...end, phase: 'playing' };
  setTimeout(function wait() {
    if (store.director.state.peek() !== 'ready') return void setTimeout(wait, 100);
    setTimeout(() => { room.value = end; }, 600);
  }, 100);
}

// 模型載好、小圖都拍完、再多等幾個畫格
let still = 0;
let count = -1;
const look = () => {
  const n = store.director.icons.value.size;
  still = store.director.state.value === 'ready' && n === count ? still + 1 : 0;
  count = n;
  if (still > 25) document.fonts.ready.then(() => Object.assign(window, { done: true }));
  else requestAnimationFrame(look);
};
look();
