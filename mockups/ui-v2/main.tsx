/** @jsxRuntime automatic @jsxImportSource preact */
import { render } from 'preact';
import type { ComponentChildren } from 'preact';
import catalog from '../../docs/levels/data/catalog.json';
import { boardView, callView, clock, menuOf, moodOf, orderViews, partSteps, praise, resultLines } from '../../src/client/play/model/hud.ts';
import { project, TILE, TOP, worldX, worldZ } from '../../src/client/play/model/view.ts';
import { seatColor } from '../../src/client/play/model/looks.ts';
import { seatOf, topHeight } from '../../src/client/play/scene/kitchen.ts';
import type { Json } from '../../src/shared/entities.ts';
import { LEVELS, levelsOf, VENUES } from '../../src/shared/levels/index.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import type { ResultInfo } from '../../src/shared/protocol.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import { cookTicks, heatState } from '../../src/shared/sim/cooking.ts';
import type { OrderWire, Process, StationWire } from '../../src/shared/sim/types.ts';
import { type Ask, BUBBLE, type Box, cover, payWidth, placeBubbles, whole } from './bubbles.ts';
import type { KitchenLook } from './kitchen-colors.ts';
import { drawKitchen, type KitchenShot, makeWorld, WALL_BACK, WALL_SHOWN, type Seat, type Snapshot, type Tool, type World } from './world.ts';

const q = new URLSearchParams(location.search);
const screenName = q.get('screen') ?? 'play';
const [W, H] = [innerWidth, innerHeight];
const u = Math.min(1.8, Math.max(0.9, Math.min(W / 667, H / 375)));
const safe = { top: 0, right: Number(q.get('sr') ?? 0), bottom: Number(q.get('sb') ?? 0), left: Number(q.get('sl') ?? 0) };
const root = document.documentElement;
root.style.fontSize = `${10 * u}px`;
for (const [k, v] of Object.entries(safe)) root.style.setProperty(`--${k}`, `${v}px`);
if (q.get('theme')) root.dataset.theme = q.get('theme')!;

/** 樣張固定是「小宇」的畫面；角色用「小廚師 3D 角色重做」最新的四位，還不是定稿 */
const ME = 1;
const SEATS: Seat[] = [
  { name: '阿明', who: 'egg' },
  { name: '小宇', who: 'mushroom' },
  { name: '小美', who: 'icecream' },
  { name: '阿華', who: 'chili' },
];
const LEVEL = ['入門', '簡單', '普通', '普通', '困難', '困難'] as const;
const hardness = (l: LevelDef) => LEVEL[l.index - 1] ?? '普通';
const VENUE_DISH: Record<string, string> = { 'alley-diner': 'beef-noodles', 'breakfast-shop': 'egg-pancake', 'granny-buffet': 'tray-porkchop' };
const minutes = (s: number) => `${Number.isInteger(s / 60) ? s / 60 : (s / 60).toFixed(1)} 分鐘`;
const price = (id: string) => (catalog.recipes as Record<string, { price?: number }>)[id]?.price;

const Img = ({ src, class: c = '' }: { src: string; class?: string }) => <img src={src} class={c} alt="" draggable={false} />;
const PATHS = {
  back: 'M15 5l-7 7 7 7',
  left: 'M14.5 6l-6 6 6 6',
  right: 'M9.5 6l6 6-6 6',
  share: 'M12 15V4M8 7.5L12 3.5l4 4M6 11v8h12v-8',
  plus: 'M12 5v14M5 12h14',
  pause: 'M9 6v12M15 6v12',
  down: 'M12 5v12M7 12.5l5 5 5-5',
  check: 'M5 12.5l4.5 4.5L19 7.5',
  gear: 'M4 10v4h4l5 4V6L8 10zM16 9q3 3 0 6M18.5 6.5q5 5.5 0 11',
};
const Icon = ({ name }: { name: keyof typeof PATHS }) => (
  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
    <path d={PATHS[name]} />
  </svg>
);
const Pie = ({ left, mood, px }: { left: number; mood: string; px?: string }) => (
  <i class={`pie ${mood}`} style={{ '--left': `${Math.max(0.02, left) * 360}deg`, ...(px ? { width: px, height: px } : {}) }} />
);

// ───────── 選關大廳 ─────────
function Lobby({ w }: { w: World }) {
  const stars: Record<string, number> = { '1-1': 3, '1-2': 3, '1-3': 2 };
  const open = new Set(['1-1', '1-2', '1-3', '1-4', '2-1', '2-2']);
  const picked = LEVELS.find((l) => l.id === (q.get('level') ?? '1-4'))!;
  const hats = ['egg', 'mushroom', 'chili'] as const;
  const friends = [
    { ...SEATS[0]!, ready: true, act: 'wave' as const },
    { ...SEATS[2]!, ready: false, act: null },
    null,
  ];
  const Venue = ({ id }: { id: string }) => {
    const v = VENUES.find((x) => x.id === id)!;
    const all = levelsOf(v.id);
    const got = all.reduce((sum, l) => sum + (stars[l.id] ?? 0), 0);
    return (
      <>
        <header class="signboard">
          <span class="plate"><Img src={w.food(VENUE_DISH[id]!)} /></span>
          <h2>{v.name}</h2>
          <span class="tally"><Img src={w.star(true)} />{got}<small>/{all.length * 3}</small></span>
          <button type="button" class="ask" aria-label={`${v.name}玩法`}>?</button>
        </header>
        <div class="grid">
          {all.map((l) => {
            const ok = open.has(l.id);
            return (
              <button type="button" key={l.id} class={`card ${l.id === picked.id ? 'on' : ''} ${ok ? '' : 'shut'}`}>
                <span class="column">
                  {[2, 1, 0].map((k) => <Img key={k} src={w.star((stars[l.id] ?? 0) > k)} />)}
                </span>
                <span class="thumb">
                  <Img src={w.scene(l.id, 288, 192)} />
                  <em class="stand-in">暫代</em>
                </span>
                <span class="label"><b>{l.name}</b><small class={`hard h${l.index}`}>{ok ? hardness(l) : '先過前一關'}</small></span>
              </button>
            );
          })}
        </div>
      </>
    );
  };
  return (
    <main class="lobby">
      <section class="booth">
        <header>
          <button type="button" class="round" aria-label="離開房間"><Icon name="back" /></button>
          <button type="button" class="code"><small>房號</small><b>K7QM</b><span><Icon name="share" />邀請</span></button>
          <button type="button" class="round" aria-label="聲音"><Icon name="gear" /></button>
        </header>
        <div class="me">
          <div class="mirror">
            <Img src={w.face('mushroom', 420, 420, { yaw: 0.22, act: 'wave', at: 0.57, dist: 3.55, pitch: 0.1 })} class="self" />
            <p class="tag"><b>小宇</b><small>你</small><span>菇菇</span></p>
            <div class="tools">
              <button type="button">造型</button>
              <button type="button">隨機</button>
            </div>
          </div>
          <div class="rack" role="group" aria-label="換帽子">
            <button type="button" class="step" aria-label="上一頂"><Icon name="left" /></button>
            {hats.map((h) => (
              <button type="button" key={h} class={h === 'mushroom' ? 'hat on' : 'hat'}><Img src={w.hat(h)} /></button>
            ))}
            <button type="button" class="step" aria-label="下一頂"><Icon name="right" /></button>
          </div>
        </div>
        <ul class="friends">
          {friends.map((f, k) =>
            f ? (
              <li key={f.name} class={f.ready ? 'here ready' : 'here'}>
                <Img src={w.face(f.who, 260, 220, { yaw: k ? -0.15 : 0.2, act: f.act, at: 0.62, dist: 3.1, pitch: 0.08 })} />
                <b>{f.name}</b>
                <small>{f.ready ? <><Icon name="check" />準備好了</> : '還沒準備'}</small>
              </li>
            ) : (
              <li key="empty">
                <button type="button" class="empty">
                  <Img src={w.face('chili', 260, 260, { yaw: 0, at: 0.62, dist: 3.9, pitch: 0.08 })} />
                  <span><Icon name="plus" />邀請</span>
                </button>
              </li>
            ),
          )}
        </ul>
      </section>

      <section class="levels">
        <div class="scroll">
          <Venue id="alley-diner" />
          <Venue id="breakfast-shop" />
        </div>
        <footer class="chosen">
          <span class="thumb"><Img src={w.scene(picked.id, 288, 192)} /></span>
          <span class="what">
            <b>{picked.name}</b>
            <small>{hardness(picked)}・{minutes(picked.seconds)}</small>
          </span>
          <button type="button" class="go">開始<small>還有 1 人沒準備</small></button>
        </footer>
      </section>
    </main>
  );
}

// ───────── 今日菜單 ─────────
const Steps = ({ w, id }: { w: World; id: string }) => (
  <span class="steps">
    {partSteps(id).map((p) => (
      <span class="chain" key={p.item}>
        <span class="raw"><Img src={w.raw(p.item)} /></span>
        {p.steps.map((s) => <span class="tool" key={s}><Img src={w.tool(s as Tool)} /></span>)}
      </span>
    ))}
  </span>
);
function Menu({ w, level, marks }: { w: World; level: LevelDef; marks: number[] }) {
  const dishes = menuOf(level);
  const ready = [true, true, false, true];
  return (
    <main class="menu">
      <div class={`hanger n${dishes.length}`}>
        <header>
          <span class="thumb"><Img src={w.scene(level.id, 288, 192)} /><em class="stand-in">暫代</em></span>
          <span class="name"><small>{VENUES.find((v) => v.id === level.venue)!.name}　第 {level.index} 關</small><b>{level.name}</b></span>
          <h1>今日菜單</h1>
          <span class="targets" role="img" aria-label={`一顆星 ${marks[0]} 分，兩顆星 ${marks[1]} 分，三顆星 ${marks[2]} 分`}>
            {marks.map((m, k) => <span key={m}><span class="icons">{Array.from({ length: k + 1 }, (_, i) => <Img key={i} src={w.star(true)} />)}</span>{m}</span>)}
          </span>
        </header>
        <ul>
          {dishes.map((id) => (
            <li key={id}>
              <span class="dish"><Img src={w.food(id, 320)} /></span>
              <b>{recipeOf(id).name}</b>
              <Steps w={w} id={id} />
              {price(id) !== undefined && <em class="price">${price(id)}</em>}
            </li>
          ))}
        </ul>
      </div>
      <footer>
        <p class="how">{level.service === 'table' ? <>走到桌邊<b>點餐</b>，做好<b>端過去</b>，吃完<b>收盤子</b></> : <>看客人頭上的單，做好<b>點出餐口</b>送出去</>}</p>
        <ul class="crew">
          {SEATS.map((s, k) => (
            <li key={s.name} class={ready[k] ? 'ok' : ''} style={{ '--seat': seatColor(k) }}>
              <Img src={w.face(s.who, 160, 160, { yaw: 0, at: 0.78, dist: 2.3, pitch: 0.05 })} />
              {ready[k] && <Icon name="check" />}
            </li>
          ))}
        </ul>
        <p class="wait"><b>等小美載入</b><small>最多再等 12 秒</small></p>
      </footer>
    </main>
  );
}

// ───────── 遊戲中 ─────────
/** 太寬的圖（刀、肉片）最多佔高度的幾倍寬 */
const WIDEST = 1.25;
function Rail({ w, level }: { w: World; level: LevelDef }) {
  // 圖示盡量大：先扣掉成品盤和間距，剩下的寬度分給全部圖示
  const groups = menuOf(level).map(partSteps);
  const pics = groups.flat().flatMap((p) => [w.raw(p.item), ...p.steps.map((s) => w.tool(s as Tool))]);
  const wide = pics.reduce((sum, url) => sum + Math.min(WIDEST, w.ratio(url)), 0);
  const cuts = groups.flat().length - groups.length;
  // 四道菜擠在一起時，盤子和間距小一點，省下的寬度給圖示
  const tight = groups.length > 3;
  const [frame, apart, cut] = tight ? [5.7, 0.5, 0.65] : [6.9, 1, 0.95];
  const room = (W - safe.left - safe.right) / (10 * u) - 1.6 - groups.length * frame - (groups.length - 1) * apart - cuts * cut - (pics.length - groups.length) * 0.2;
  return (
    <nav class={tight ? 'rail tight' : 'rail'} aria-label="食譜" style={{ '--icon': `${Math.min(3, room / wide)}rem`, '--widest': WIDEST }}>
      {menuOf(level).map((id) => {
        return (
          <button type="button" key={id} class="recipe">
            <span class="dome"><Img src={w.food(id)} /></span>
            <span class="tray"><b>{recipeOf(id).name}</b><Steps w={w} id={id} /></span>
          </button>
        );
      })}
    </nav>
  );
}
/** 食譜欄高度：介面縮小時也不低於 44 */
const rail = Math.max(48 * u, 44);
/** 廚房四邊的留白；很矮的畫面少留一點，格子才有 40 */
const gap = H < 350 ? 3 : 5 * u;
export const padOf = () => ({ top: safe.top + gap, right: safe.right + 5 * u, bottom: safe.bottom + rail + gap, left: safe.left + 5 * u });

/** 三顆星平均排開，每一段各自往上爬；照分數比例排的話第二、三顆會疊在一起 */
const climb = (score: number, marks: readonly number[]): number => {
  let from = 0;
  for (let k = 0; k < marks.length; k++) {
    const to = marks[k]!;
    if (score < to) return (k + (score - from) / Math.max(1, to - from)) / marks.length;
    from = to;
  }
  return 1;
};
function Play({ w, shot, snap, marks }: { w: World; shot: KitchenShot; snap: Snapshot; marks: number[] }) {
  const { level, map, view, poses } = shot;
  const entities = new Map(Object.entries(snap.entities)) as ReadonlyMap<string, Json>;
  const { tick } = snap;
  const board = boardView(entities, tick, level)!;
  const orders = orderViews(entities, tick);
  const { w: gw, h: gh } = map.grid;
  const at = (x: number, y: number, h: number, dx = 0, dz = 0) => project(view, worldX(gw, x) + dx, h, worldZ(gh, y) + dz);

  const asks: (Ask & { view: (typeof orders)[number] | null })[] = [];
  const faces: Box[] = [];
  const serves = map.stations.filter((s) => s.kind === 'serve' && !(entities.get(s.id) as StationWire | undefined)?.off);
  const headAt = (s: (typeof map.stations)[number]) => {
    const seat = seatOf(map, s);
    const raise = s.kind === 'serve' ? 0.2 : 0;
    const top = at(s.x, s.y, seat.y + raise + 0.9, seat.x, seat.z);
    const chin = at(s.x, s.y, seat.y + raise + 0.42, seat.x, seat.z);
    return { x: top.x, y: top.y, chin: chin.y };
  };
  const faceOf = (h: { x: number; y: number; chin: number }) => ({ x: h.x - 12 * u, y: h.y, w: 24 * u, h: h.chin - h.y });
  let line = 0;
  for (const o of orders) {
    const s = o.table ? map.byId.get(o.table) : serves[line++ % Math.max(1, serves.length)];
    if (!s) continue;
    const head = headAt(s);
    faces.push(faceOf(head));
    const seat = seatOf(map, s);
    const toward = Math.abs(seat.x) > Math.abs(seat.z) ? (seat.x > 0 ? 'left' : 'right') : seat.z > 0 ? 'above' : 'below';
    asks.push({ id: o.key, ...head, toward, w: (o.asking ? BUBBLE.ask : BUBBLE.one + (o.dishes.length - 1) * BUBBLE.more) * u, h: BUBBLE.h * u, left: o.left, view: o });
  }
  // 吃完叫人收錢的客人：只有這時候才指名（BENCHMARK §4.5）
  const call = callView(entities, tick);
  const payer = call && map.byId.get(call.at);
  if (call && payer) {
    const head = headAt(payer);
    faces.push(faceOf(head));
    const seat = seatOf(map, payer);
    const toward = Math.abs(seat.x) > Math.abs(seat.z) ? (seat.x > 0 ? 'left' : 'right') : seat.z > 0 ? 'above' : 'below';
    asks.push({ id: 'pay', ...head, toward, w: payWidth(call.seat === null ? '誰都可以' : SEATS[call.seat]!.name) * u, h: BUBBLE.h * u, left: -1, view: null });
  }
  // 正在吃的客人沒有泡泡，但臉一樣不能蓋
  const eating: { id: string; x: number; y: number }[] = [];
  for (const s of map.stations) {
    if (!(entities.get(s.id) as StationWire | undefined)?.eat) continue;
    const head = headAt(s);
    faces.push(faceOf(head));
    eating.push({ id: s.id, x: head.x, y: (head.y + head.chin) / 2 });
  }
  /** 名牌可以放的位置：腳下、頭上、腳邊兩側。先算好，等泡泡放完再挑沒被擋到的 */
  const tags: { seat: number; spots: Box[] }[] = [];
  for (const p of poses) {
    const top = at(p.x, p.y, 1.02);
    const chin = at(p.x, p.y, 0.45);
    faces.push({ x: top.x - 15 * u, y: top.y, w: 30 * u, h: chin.y - top.y });
    const foot = at(p.x, p.y, 0, 0, 0.27);
    const tag = (x: number, y: number): Box => ({ x: x - 16 * u, y, w: 32 * u, h: 15 * u });
    tags.push({ seat: p.seat, spots: [tag(foot.x, foot.y), tag(foot.x, top.y - 13 * u), tag(foot.x - 32 * u, foot.y - 12 * u), tag(foot.x + 32 * u, foot.y - 12 * u)] });
  }
  const R = W - safe.right;
  const hud: Box[] = [
    { x: safe.left + 6 * u, y: 6 * u, w: 92 * u, h: 52 * u },
    { x: safe.left + 6 * u, y: 64 * u, w: 44 * u, h: 96 * u },
    { x: R - 92 * u, y: 6 * u, w: 86 * u, h: 36 * u },
    { x: R - 50 * u, y: 50 * u, w: 44 * u, h: 46 * u },
  ];
  const area: Box = { x: safe.left + 7, y: 7, w: W - safe.left - safe.right - 14, h: H - safe.bottom - rail - 18 * u };
  // 叫到自己時，上緣多一條提示：左右挪到不蓋住客人和爐火的地方
  const strip: Box = { x: safe.left + 104 * u, y: 5 * u, w: 134 * u, h: 27 * u };
  if (call?.seat === ME) {
    const rings = map.stations.filter((s) => (entities.get(s.id) as StationWire | undefined)?.cook).map((s) => {
      const p = at(s.x, s.y, topHeight(s) + 0.42);
      return { x: p.x - 11 * u, y: p.y - 11 * u, w: 22 * u, h: 22 * u };
    });
    let least = Number.POSITIVE_INFINITY;
    for (let x = safe.left + 104 * u; x <= R - 98 * u - strip.w; x += 6 * u) {
      const cost = [...faces, ...rings].reduce((sum, b) => sum + cover({ ...strip, x }, b), 0) + Math.abs(x + strip.w / 2 - W / 2) * 0.1;
      if (cost < least) [least, strip.x] = [cost, x];
    }
    hud.push(strip);
  }
  const placed = placeBubbles(asks, area, hud, [...faces, ...tags.map((t) => t.spots[0]!)]);
  const solid = placed.map((b) => whole(b, u));
  const names: (Box & { seat: number })[] = [];
  for (const t of tags) {
    const cost = (s: Box, k: number) => k * 40 + [...solid, ...names, ...hud].reduce((sum, b) => sum + cover(s, b) * 10, 0) + (k ? faces.reduce((sum, b) => sum + cover(s, b), 0) : 0);
    const best = t.spots.map((s, k) => ({ s, c: cost(s, k) })).sort((a, b) => a.c - b.c)[0]!;
    names.push({ ...best.s, seat: t.seat });
  }
  const mine = call && call.seat === ME ? placed.find((b) => b.id === 'pay') : undefined;
  const meAt = poses.find((p) => p.seat === ME);
  // 從自己指向叫你的客人；很近就不用畫
  const trail: { x: number; y: number; a: number }[] = [];
  if (mine && meAt) {
    const from = at(meAt.x, meAt.y, 0.3);
    const to = headAt(payer!);
    const len = Math.hypot(to.x - from.x, to.y - from.y);
    const a = Math.atan2(to.y - from.y, to.x - from.x);
    if (len > 70 * u) for (const k of [30, 41, 52]) trail.push({ x: from.x + Math.cos(a) * k * u, y: from.y + Math.sin(a) * k * u, a });
    if (trail.some((t) => solid.some((b) => cover({ x: t.x - 6, y: t.y - 6, w: 12, h: 12 }, b)))) trail.length = 0;
  }
  (window as unknown as { report: object }).report = {
    placed, faces, hud, names, solid, call, guests: [...asks.map((a) => ({ id: a.id, x: a.x, y: (a.y + a.chin) / 2 })), ...eating], asks: asks.map(({ view: _, ...a }) => a),
    seats: map.stations.filter((s) => s.kind === 'table' || s.kind === 'serve').map((s) => ({ id: s.id, ...headAt(s) })), u,
    cell: project(view, TILE / 2, TOP, 0).x - project(view, -TILE / 2, TOP, 0).x,
    wallTop: project(view, 0, WALL_SHOWN, (-gh / 2) * TILE - WALL_BACK).y,
  };

  const held = (snap.entities[`c${ME}`] as { h?: { t: string; c?: string[]; p?: string } } | undefined)?.h;
  const heldDish = held?.t === 'plate' ? menuOf(level).find((id) => recipeOf(id).parts.slice().sort().join() === [...(held.c ?? [])].sort().join()) : undefined;
  return (
    <div class="hud">
      {placed.map((b) => {
        const o = asks.find((a) => a.id === b.id)!.view;
        const box = { left: `${b.x}px`, top: `${b.y}px`, width: `${b.w}px`, height: `${b.h}px`, '--tail': `${Math.min(b.w - 12 * u, Math.max(12 * u, b.tail))}px` };
        if (!o) {
          const who = call!.seat === null ? null : SEATS[call!.seat]!;
          return (
            <div key={b.id} class={`bubble pay ${b.side}`} style={{ ...box, '--seat': call!.seat === null ? 'var(--ink-2)' : seatColor(call!.seat) }}>
              <Pie left={call!.left} mood={call!.left > 0.5 ? 'green' : call!.left > 0.2 ? 'yellow' : 'red'} />
              {who && <span class="pic face"><Img src={w.face(who.who, 160, 160, { yaw: 0, at: 0.78, dist: 2.3, pitch: 0.05 })} /></span>}
              <span class={who ? 'coin' : 'coin big'}><Img src={w.coin()} /></span>
              <em class="callee">{who ? who.name : '誰都可以'}</em>
            </div>
          );
        }
        return (
          <div key={b.id} class={`bubble ${b.side} ${o.mood} ${o.asking ? 'asking' : ''}`} style={box}>
            <Pie left={o.left} mood={o.mood} />
            {o.asking ? <b>點餐</b> : o.dishes.map((d, k) => <span key={k} class={d.done ? 'pic done' : 'pic'}><Img src={w.food(d.id)} /></span>)}
            {o.hurry && <em class="hurry">急</em>}
          </div>
        );
      })}
      {map.stations.map((s) => {
        const wire = entities.get(s.id) as StationWire | undefined;
        if (!wire?.cook || wire.cook.k === undefined || !s.item) return null;
        const p = at(s.x, s.y, topHeight(s) + 0.42);
        const state = heatState(s.item as Process, wire.cook, tick);
        const done = Math.min(1, (tick - wire.cook.k) / cookTicks(s.item as Process));
        return <span key={s.id} class={`cook ${state}`} style={{ left: `${p.x}px`, top: `${p.y}px`, '--done': `${done * 360}deg` }} />;
      })}
      {trail.map((t, k) => <i key={k} class="toward" style={{ left: `${t.x}px`, top: `${t.y}px`, '--turn': `${t.a}rad`, '--seat': seatColor(ME), opacity: 0.55 + k * 0.2 }} />)}
      {names.map((n) => <span key={n.seat} class={n.seat === ME ? 'who me' : 'who'} style={{ left: `${n.x + n.w / 2}px`, top: `${n.y}px`, '--seat': seatColor(n.seat) }}>{SEATS[n.seat]!.name}</span>)}
      {mine && <p class="called" role="status" style={{ left: `${strip.x}px`, top: `${strip.y}px`, width: `${strip.w}px`, height: `${strip.h}px`, '--seat': seatColor(ME) }}><Img src={w.coin()} />客人叫你收錢</p>}

      <div class="score">
        <Img src={w.coin()} />
        <b>{board.score}</b>
        <span class="track" role="img" aria-label={board.next === null ? '三星全拿' : `下一顆星 ${board.next} 分`}>
          <i style={{ width: `${climb(board.score, marks) * 100}%` }} />
          {[1 / 3, 2 / 3, 1].map((x, k) => <span key={k} style={{ left: `${x * 100}%` }}><Img src={w.star(board.stars > k)} /></span>)}
        </span>
      </div>
      <div class="time">
        <span class="signal" role="img" aria-label="網路順暢"><i /><i /><i /></span>
        <b>{clock(board.seconds ?? 0)}</b>
      </div>
      <button type="button" class="round pause" aria-label="暫停"><Icon name="pause" /></button>
      <div class="hands">
        {held && (
          <button type="button" class="round drop" aria-label="放下手上的東西">
            <Img src={heldDish ? w.food(heldDish) : w.raw('tomato')} />
            <small>放下</small>
          </button>
        )}
        <button type="button" class="round emote" aria-label="表情">
          <Img src={w.face('mushroom', 160, 160, { yaw: 0, at: 0.78, dist: 2.3, pitch: 0.05 })} />
          <small>喊話</small>
        </button>
      </div>
      <Rail w={w} level={level} />
    </div>
  );
}

// ───────── 結算 ─────────
function Result({ w, r }: { w: World; r: ResultInfo }) {
  const level = LEVELS.find((l) => l.id === r.level)!;
  const lines = resultLines(r);
  const next = r.stars < 3 ? r.marks[r.stars as 0 | 1 | 2] - r.score : 0;
  const Cook = ({ k }: { k: number }) => (
    <figure style={{ '--seat': seatColor(k) }}>
      <Img src={w.face(SEATS[k]!.who, 360, 480, { yaw: k === 0 || k === 1 ? 0.3 : -0.3, act: 'cheer', at: 0.62, dist: 4.1, pitch: 0.06 })} />
      <figcaption><b>{SEATS[k]!.name}</b><small>{praise(r, k)}</small></figcaption>
    </figure>
  );
  return (
    <main class="result">
      <div class="team"><Cook k={1} /><Cook k={0} /></div>
      <section class="bill">
        <header><h1>結帳單</h1><p>{level.name}<small>{r.crew} 人</small></p></header>
        <ul>
          {lines.map((l) => (
            <li key={l.label} class={l.value < 0 ? 'loss' : ''}><span>{l.label}</span><i /><b>{l.value < 0 ? `−${-l.value}` : `+${l.value}`}</b></li>
          ))}
        </ul>
        <p class="total"><span>總分</span><b>{r.score}</b><em class="stamp">新紀錄</em></p>
        <div class="medals">
          {[0, 1, 2].map((k) => (
            <span key={k} class={r.stars > k ? 'on' : ''}><Img src={w.star(r.stars > k, 220)} /><small>{r.marks[k as 0 | 1 | 2]}</small></span>
          ))}
        </div>
        <p class="next">{next > 0 ? <>再 <b>{next}</b> 分就三顆星</> : '三顆星全拿'}</p>
        <footer>
          <button type="button" class="go">再來一次</button>
          <button type="button" class="second">回選關</button>
        </footer>
      </section>
      <div class="team right"><Cook k={2} /><Cook k={3} /></div>
    </main>
  );
}

// ───────── 開場 ─────────
const world = await makeWorld(document.querySelector('canvas')!, (q.get('kitchen') as KitchenLook) ?? 'calm');
const id = q.get('level') ?? '1-4';
const level = LEVELS.find((l) => l.id === id)!;
const at = Number(q.get('at') ?? 0);
const load = (path: string) => fetch(path).then((r) => r.json());
let page: ComponentChildren = null;
let draw = () => {};
document.body.className = screenName;
if (screenName === 'play' || screenName === 'menu') {
  const state = await load(`./state/${id}-4.json`);
  const snap = state.shots[at] as Snapshot;
  if (q.has('tense')) {
    // 只把一位客人的耐心調低，看得到黃色與紅色
    const [first] = Object.entries(snap.entities).filter(([k, v]) => k[0] === 'o' && !(v as { ask?: 1 }).ask);
    if (first) {
      const o = first[1] as unknown as OrderWire;
      o.d = snap.tick + Math.round(o.n * 0.2);
    }
  }
  const size = { w: W, h: H, pad: screenName === 'menu' ? { top: 6, right: 6, bottom: 6, left: 6 } : padOf() };
  const shot = drawKitchen(world, id, screenName === 'menu' ? { tick: 0, entities: { g: snap.entities.g!, ...Object.fromEntries(SEATS.map((_, k) => [`c${k}`, { x: (3 + k * 1.3) * 256, y: 4 * 256, f: 2 }])) } } : snap, SEATS, size);
  draw = () => {
    world.stage.look(shot.view, Math.hypot(shot.map.grid.w, shot.map.grid.h) * 0.42);
    world.stage.render();
  };
  page = screenName === 'menu' ? <Menu w={world} level={level} marks={state.summary.marks} /> : <Play w={world} shot={shot} snap={snap} marks={state.summary.marks} />;
} else {
  // 大廳和結算：同一間真的 3D 廚房當背景，拉近、放糊
  const shot = drawKitchen(world, screenName === 'result' ? id : '1-1', null, [], { w: W, h: H, pad: { top: -40, right: -120, bottom: -150, left: -120 } });
  draw = () => {
    world.stage.look(shot.view, 5);
    world.stage.render();
  };
  page = screenName === 'result' ? <Result w={world} r={await load('./state/result-1-4.json')} /> : <Lobby w={world} />;
}
render(page, document.getElementById('ui')!);
void moodOf;
draw();
await document.fonts.ready;
await Promise.all([...document.images].map((i) => i.decode().catch(() => {})));
(window as unknown as { done: boolean }).done = true;
{
  const all = world.kit.piece('wall', 'alley-diner').p;
  let [hi, back] = [-9, 9];
  for (let k = 0; k < all.length; k += 3) [hi, back] = [Math.max(hi, all[k + 1]!), Math.min(back, all[k + 2]!)];
  console.log('牆露出的高度', hi.toFixed(3), '背面', back.toFixed(3), JSON.stringify((window as unknown as { report?: { cell: number; wallTop: number } }).report && { cell: (window as unknown as { report: { cell: number } }).report.cell, wallTop: (window as unknown as { report: { wallTop: number } }).report.wallTop }));
}
