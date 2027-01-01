import type { ScreenRect } from '../../../../shared/levels/types.ts';
import { recipeOf } from '../../../../shared/recipes.ts';
import type { StationWire } from '../../../../shared/sim/types.ts';
import {
  areaOf,
  aroundOf,
  headOf,
  type Plan,
  planBubbles,
  type Sight,
  sceneryOf,
  seatedChairs,
  tableBubbles,
} from '../../model/bubble-plan.ts';
import {
  type Box,
  BUBBLE,
  cover,
  framed,
  orderWidth,
  type Placed,
  payWidth,
  placeOne,
  within,
} from '../../model/bubbles.ts';
import { payStripPlace, type StripAvoid } from '../../model/hints.ts';
import type { CallView, OrderView } from '../../model/hud.ts';
import { type PartySignView, type PartySpotCache, partySignViews } from '../../model/party.ts';
import { hostGroupsOf, layoutHostBadges } from '../../model/seating.ts';
import { type Place, placeId, shifted, wholeMap } from '../../model/seats.ts';
import { worldX, worldZ } from '../../model/view.ts';
import { type Bubbled, callee } from './bubble.ts';
import { type OverlayFrame, PAYER, topNotes } from './frame.ts';
import { badgeAt, stockPillAt } from './stations.ts';

/** 點餐和結帳的泡泡放在哪裡：開關卡時算好，跟著走開的客人，剛送到的菜留一下綠勾（怎麼畫在 bubble.ts） */

/** 剛送到的菜保留綠勾幾秒後再從泡泡移出（問題 67） */
const DONE_FLASH_SEC = 0.6;

/** 一張單的泡泡多寬（還沒乘介面倍率）；沒有任何要畫的菜時回 0 */
const bubbleWidth = (o: OrderView, dishes: OrderView['dishes'] = o.dishes): number => {
  if (o.asking) return BUBBLE.ask;
  if (o.waiting) return orderWidth(1);
  if (dishes.length === 0) return 0;
  return orderWidth(dishes.reduce((n, d) => n + (d.more === undefined ? 1 : 2), 0));
};

const NO_PLAN: Plan = { places: new Map(), orders: new Map(), pays: new Map(), spares: new Map() };

export class Places {
  /** 每個位置的泡泡放哪裡，和它是替哪一關、哪個畫面大小算的 */
  private plan: Plan = NO_PLAN;
  private key = '';
  private planned: Sight['view'] | null = null;
  /** 現在有哪些泡泡 */
  readonly now = new Map<string, Bubbled>();
  /** 「客人叫你收錢」那一條；叫到自己時才有 */
  strip: Box | null = null;
  /** 大桌預告牌子與快取位置（跟著 arrange 的 key 重算） */
  partySigns: readonly PartySignView[] = [];
  private readonly partySpots: PartySpotCache = new Map();
  /** 泡泡出現多久了：剛出現時彈一下 */
  private readonly ages = new Map<string, number>();
  /** 站著等菜的客人，泡泡放哪裡（人沒動、也沒被擋到就不換位置） */
  private readonly strolls = new Map<string, { at: string; box: Placed }>();
  /** 客人走開的座位上，還沒送到的飲料：提醒要放哪一桌 */
  drinks: { box: Box; dish: string }[] = [];
  /** 每張單上一格各道菜是否已送到（重連／中途加入已送到的不閃綠勾，問題 67） */
  private readonly dishSeen = new Map<string, boolean[]>();
  /** 剛送到的菜綠勾留到哪個時間點（單號:格號 → 秒數） */
  private readonly dishFlash = new Map<string, number>();

  clear(): void {
    this.ages.clear();
    this.strolls.clear();
    this.drinks = [];
    this.dishSeen.clear();
    this.dishFlash.clear();
    this.now.clear();
    this.plan = NO_PLAN;
    this.key = '';
    this.strip = null;
    this.partySigns = [];
    this.partySpots.clear();
  }

  /** 這一格泡泡出現第幾秒了 */
  age(id: string, step: number): number {
    const age = (this.ages.get(id) ?? 0) + step;
    this.ages.set(id, age);
    return age;
  }

  /** 泡泡不見的單，下次出現要重新彈一下 */
  forget(): void {
    for (const id of this.ages.keys()) if (!this.now.has(id)) this.ages.delete(id);
  }

  /** 大桌預告牌子：要在 arrange 之後算（要用這次的泡泡位置） */
  signs(f: OverlayFrame, rect: ScreenRect): readonly PartySignView[] {
    this.partySigns = partySignViews(
      { level: f.level, map: f.map, view: f.localView ?? f.view, u: f.u, safe: f.safe, rect, tall: f.tall },
      f.entities,
      f.tick,
      this.plan,
      this.partySpots,
    );
    return this.partySigns;
  }

  /** 計算每張單這一格要顯示哪些菜：剛送到的留 0.6 秒綠勾，之後移出；首次見到就已送到的直接不顯示（問題 67） */
  visibleDishes(orders: readonly OrderView[], t: number): Map<string, OrderView['dishes']> {
    const active = new Set(orders.map((o) => o.key));
    for (const key of this.dishSeen.keys()) {
      if (!active.has(key)) this.dishSeen.delete(key);
    }
    for (const [k, until] of this.dishFlash) {
      const orderKey = k.slice(0, k.lastIndexOf(':'));
      if (!active.has(orderKey) || until <= t) this.dishFlash.delete(k);
    }
    const out = new Map<string, OrderView['dishes']>();
    for (const o of orders) {
      const prev = this.dishSeen.get(o.key);
      if (o.asking || o.waiting) {
        out.set(o.key, o.dishes);
      } else {
        const shown: OrderView['dishes'] = [];
        for (let i = 0; i < o.dishes.length; i++) {
          const d = o.dishes[i]!;
          if (!d.done) {
            shown.push(d);
            continue;
          }
          const k = `${o.key}:${i}`;
          if (prev !== undefined && prev[i] === false) {
            this.dishFlash.set(k, t + DONE_FLASH_SEC);
            shown.push(d);
          } else if ((this.dishFlash.get(k) ?? -1) > t) {
            shown.push(d);
          }
        }
        out.set(o.key, shown);
      }
      this.dishSeen.set(
        o.key,
        o.dishes.map((d) => d.done),
      );
    }
    return out;
  }

  /** 泡泡的位置開關卡時算好，整局不動；畫面大小或區域變了才重算 */
  arrange(
    f: OverlayFrame,
    orders: readonly OrderView[],
    visible: ReadonlyMap<string, OrderView['dishes']>,
    call: CallView | null,
    rect: ScreenRect,
  ): void {
    const { u, safe, waits } = f;
    const view = f.localView ?? f.view;
    const { tall = 0 } = f;
    const key = `${f.level.id}|${waits}|${rect.join(',')}|${tall}`;
    if (key !== this.key || view !== this.planned) {
      [this.key, this.planned] = [key, view];
      this.plan = planBubbles(
        { level: f.level, map: f.map, view, u, safe, rect, tall },
        topNotes(f, view.width),
      );
      this.strip = null;
      this.partySpots.clear();
      this.strolls.clear();
    }
    const { plan } = this;
    this.now.clear();
    const put = (id: string, slot: Placed | undefined, place: Place | undefined, w: number) => {
      if (!slot || !place) return;
      const head = headOf(view, place);
      this.now.set(id, { head, box: within(slot, w * u, head.x) });
    };
    const taken = new Set<string>();
    if (f.level.seating?.ordersPerTable) {
      // 整桌一起點菜：每桌一個泡泡，避開候位人數牌和坐著的客人（問題 91）
      const [ox, oy, rw, rh] = rect;
      const sight: Sight = { level: f.level, map: f.map, view, u, safe, rect, tall: f.tall };
      const hostNow = hostGroupsOf(f.entities, f.level, f.tick, f.map, f.chefs).filter(
        (g) => g.x >= ox && g.x <= ox + rw - 1 && g.y >= oy && g.y <= oy + rh - 1,
      );
      const badgeAvoid = layoutHostBadges(hostNow, f.view, f.map, u, safe, null).map((b) => b.badgeBox);
      const asks = orders.flatMap((o) => {
        const w = bubbleWidth(o, visible.get(o.key) ?? o.dishes);
        const table = o.table ? f.map.byId.get(o.table)?.table : undefined;
        return w > 0 && table !== undefined ? [{ id: o.key, table, w: w * u }] : [];
      });
      // 庫存牌畫在泡泡上面，一起避開才不會壓到菜的圖
      const pills = f.map.stations
        .filter((s) => s.x >= ox && s.x < ox + rw && s.y >= oy && s.y < oy + rh)
        .filter((s) => (f.entities.get(s.id) as StationWire | undefined)?.stk)
        .map((s) => {
          const p = stockPillAt(f, s);
          return { x: p.x - 26 * u, y: p.y - 13 * u, w: 52 * u, h: 26 * u };
        });
      const chairs = seatedChairs(f.entities, orders);
      const more = [...topNotes(f, view.width), ...badgeAvoid, ...pills];
      const placed = tableBubbles(sight, asks, chairs, more);
      for (const [id, at] of placed) this.now.set(id, at);
    } else {
      for (const o of orders) {
        const w = bubbleWidth(o, visible.get(o.key) ?? o.dishes);
        if (w <= 0) continue;
        const at = placeId(o.table ?? undefined, o.stand);
        taken.add(at);
        if (!f.away?.has(o.key)) put(o.key, plan.orders.get(at), plan.places.get(at), w);
      }
    }
    this.follow(f, orders, visible, rect);
    if (!call) {
      // 錢收完了：那一條要跟著收掉（問題 65）
      this.strip = null;
      return;
    }
    const at = placeId(call.at, call.stand);
    const place = plan.places.get(at);
    const both = taken.has(at) && place !== undefined;
    const slot = (both ? plan.spares : plan.pays).get(at);
    put(PAYER, slot, both ? shifted(place) : place, payWidth(callee(f, call)));
    if (call.seat !== f.me) this.strip = null;
    else this.strip ??= this.stripAt(f);
  }

  /** 離開座位的客人：泡泡跟著他走；座位上還缺飲料的話留一個小牌子 */
  private follow(
    f: OverlayFrame,
    orders: readonly OrderView[],
    visible: ReadonlyMap<string, OrderView['dishes']>,
    rect: ScreenRect,
  ): void {
    this.drinks = [];
    const away = f.away;
    if (!away?.size) return;
    const { u, safe } = f;
    const view = f.localView ?? f.view;
    const [ox, oy, rw, rh] = rect;
    const sight: Sight = { level: f.level, map: f.map, view, u, safe, rect, tall: f.tall };
    const here = orders.flatMap((o) => {
      const g = away.get(o.key);
      if (!g || g.x < ox - 0.5 || g.x > ox + rw - 0.5 || g.y < oy - 0.5 || g.y > oy + rh - 0.5) return [];
      const head = headOf(view, { x: worldX(rw, g.x - ox), y: f.tall ?? 0, z: worldZ(rh, g.y - oy) });
      return [{ o, g, head }];
    });
    for (const { o, g } of here) {
      const dish = o.dishes.find((d) => !d.done && recipeOf(d.id).container === null)?.id;
      const place = this.plan.places.get(g.at);
      if (!dish || !place) continue;
      const head = headOf(view, place);
      this.drinks.push({ dish, box: { x: head.x - 17 * u, y: head.y - 4 * u, w: 34 * u, h: 28 * u } });
    }
    const faces = here.map(({ o, head }) => ({ id: o.key, ...head, w: 0, h: 0 }));
    for (const { o, g, head } of here) {
      const bw = bubbleWidth(o, visible.get(o.key) ?? o.dishes);
      if (bw <= 0) continue;
      const [w, h] = [bw * u, BUBBLE.h * u];
      const others = [...this.now.values()].map((n) => framed(n.box, BUBBLE.edge * u));
      others.push(...this.drinks.map((d) => d.box));
      const at = `${w}|${g.x.toFixed(2)},${g.y.toFixed(2)}`;
      const old = this.strolls.get(o.key);
      let box =
        !g.moving && old?.at === at && !others.some((b) => cover(framed(old.box, BUBBLE.edge * u), b) > 0)
          ? old.box
          : null;
      if (!box && !g.moving) {
        box = placeOne({ id: o.key, ...head, w, h }, faces, aroundOf(sight, others));
        if (box) this.strolls.set(o.key, { at, box });
      }
      if (!box) {
        // 走路中（或實在沒空位）：就放在頭上，不超出畫面
        const area = areaOf(sight);
        const x = Math.min(area.x + area.w - w, Math.max(area.x, head.x - w / 2));
        const y = Math.max(area.y, head.y - h - 8 * u);
        box = { id: o.key, x, y, w, h, side: 'above' };
      }
      this.now.set(o.key, { head, box });
    }
  }

  /** 「客人叫你收錢」那一條放哪裡：上緣或食譜欄上面，挑沒蓋到客人、泡泡和爐火的地方，盡量靠上面中間 */
  private stripAt(f: OverlayFrame): Box {
    const { view, level, map, u, safe } = f;
    const rect = f.rect ?? wholeMap(map);
    const scenery = sceneryOf({ level, map, view, u, safe, rect, tall: f.tall });
    const avoid: StripAvoid[] = [
      // 工作檯和食材箱最不能蓋：蓋住了就看不到要拿什麼、切到哪裡
      ...scenery.tops.map((box) => ({ box, weight: 10 })),
      ...scenery.plates.map(({ box }) => ({ box, weight: 10 })),
      ...scenery.stocks.map((box) => ({ box, weight: 4 })),
      ...map.stations
        .filter((st) => st.kind === 'stove')
        .map((st) => badgeAt(f, st))
        .map((at) => ({ box: { x: at.x - 16, y: at.y - 16, w: 32, h: 32 }, weight: 1 })),
    ];
    for (const { box, head } of this.now.values()) {
      avoid.push({ box: framed(box, BUBBLE.edge * u), weight: 1 });
      avoid.push({
        box: { x: head.x - 12 * u, y: head.y, w: 24 * u, h: head.chin - head.y },
        weight: 1,
      });
    }
    return payStripPlace({ view, u, safe }, avoid);
  }
}
