import { NET, Q, TICK_MS } from '../../shared/config.ts';
import { type Cell, cellOf } from '../../shared/grid.ts';
import { atStation, planToStation } from '../../shared/levels/parse.ts';
import {
  arrivalTick,
  cellAt,
  type Motion,
  pathClear,
  planMove,
  poseAt,
  sameMotion,
  settle,
} from '../../shared/motion.ts';
import type { ChefWire } from '../../shared/sim/types.ts';
import type { ChefPose } from '../contract.ts';
import { Glide } from './glide.ts';
import type { Ground } from './ground.ts';
import { blankPose, writePose } from './remote.ts';

export const motionOf = (c: ChefWire): Motion => ({ x: c.x, y: c.y, f: c.f, w: c.w ?? null });

const BACKDATE_TICKS = Math.floor(NET.backdateMaxMs / TICK_MS);
/** 一次最多補算幾個 tick；更久沒畫面時（切到背景）中間的地形變化不重要 */
const MAX_CATCH_UP = 60;

interface Plan {
  m: Motion;
  goal: { id: string; at: number } | null;
  /** 新路線不能早於這個 tick（上次改道或到站） */
  fence: number;
}

/** 玩家點下去的那一刻 */
export interface When {
  /** 希望從哪個 tick 起算；通常就是現在，重連補送時是過去 */
  from: number;
  tick: number;
  now: number;
  /** 意圖大約幾個 tick 後才會到伺服器 */
  uplink: number;
}

/**
 * 自己的角色：在本機跑一份「只有走路」的伺服器規則，跟 sim/game.ts 的 move、interact、step 一致。
 * 伺服器收到意圖後會從同一個 tick 起算（ADR-0021），所以平常兩邊的結果完全相同，不需要校正。
 */
export class OwnChef {
  readonly pose: ChefPose;
  private plan: Plan;
  /** 已經決定、但要等到站之後才開始走的路線 */
  private next: Plan | null = null;
  private tick: number;
  private drawn = false;
  private readonly glide = new Glide();

  constructor(
    seat: number,
    private readonly ground: Ground,
    wire: ChefWire,
    snapTick: number,
    tick: number,
  ) {
    this.pose = blankPose(seat);
    this.tick = Math.max(Math.floor(tick), snapTick);
    this.plan = this.replay(wire, snapTick);
  }

  // ───────── 意圖 ─────────

  /**
   * 新路線從哪個 tick 起算。
   * 取整數部分而不是四捨五入：絕不能比伺服器的現在還晚，否則會被改掉。
   * 快走到工作站時改道，意圖到達伺服器前角色早就到站並動過手了，取消不掉；
   * 所以這裡也先走到站、再從站旁出發，免得走出去又被拉回來。
   */
  private startTick({ from, uplink }: When): number {
    const { goal, fence } = this.plan;
    const k = Math.max(fence, Math.floor(from));
    return goal && goal.at > k && goal.at <= Math.floor(from + uplink) ? goal.at : k;
  }

  /** 回傳要寫進意圖的 k；做不到回傳 null */
  move(cell: Cell, when: When): number | null {
    const k = this.startTick(when);
    const m = planMove(this.ground.map.grid, this.plan.m, cell, k);
    if (!m) return null;
    this.steer({ m, goal: null, fence: k }, when);
    return k;
  }

  /** 走不到回傳 null */
  interact(stationId: string, when: When): number | null {
    const station = this.ground.map.byId.get(stationId);
    if (!station) return null;
    const k = this.startTick(when);
    const plan = planToStation(this.ground.map.grid, this.plan.m, station, k);
    if (!plan) return null;
    this.steer({ m: plan.m, goal: { id: stationId, at: plan.arrive }, fence: k }, when);
    return k;
  }

  private steer(p: Plan, { tick, now }: When): void {
    if (p.fence > this.tick) {
      this.next = p;
      return;
    }
    // 起點 tick 取整數會有不到一格的零頭，一起滑掉
    this.draw(tick, now);
    this.change(p, tick, now, Number.POSITIVE_INFINITY);
  }

  /** 換成新路線，從畫面上的位置滑過去；差距到 limit 以上就直接跳。回傳差距（格） */
  private change(p: Plan, tick: number, now: number, limit: number): number {
    const { x, y } = this.pose;
    this.plan = p;
    this.next = null;
    this.glide.stop();
    this.draw(tick, now);
    const dx = x - this.pose.x;
    const dy = y - this.pose.y;
    const off = Math.hypot(dx, dy);
    if (off < limit) this.glide.start(dx, dy, now);
    this.glide.offset(now, this.pose);
    return off;
  }

  /** 目前要去的地方；站著不動時為 null */
  get heading(): { cell: Cell; station: string | null } | null {
    const { m, goal } = this.next ?? this.plan;
    const p = m.w?.p;
    if (!p) return null;
    const { grid } = this.ground.map;
    return {
      cell: cellOf(grid, Math.round(p[p.length - 2]! / Q), Math.round(p[p.length - 1]! / Q)),
      station: goal?.id ?? null,
    };
  }

  // ───────── 時間前進 ─────────

  /** 走到第 tick 個 tick：到站、停下、地形改變時重新找路 */
  advance(tick: number): void {
    const to = Math.floor(tick);
    if (to <= this.tick) return;
    for (let t = Math.max(this.tick, to - MAX_CATCH_UP) + 1; t <= to; t++) {
      this.step(this.plan, t);
      if (this.next && t >= this.next.fence) {
        this.plan = this.next;
        this.next = null;
      }
    }
    this.tick = to;
  }

  private step(p: Plan, t: number): void {
    const { map } = this.ground;
    const { grid } = map;
    const interact = (id: string): boolean => {
      const plan = planToStation(grid, p.m, map.byId.get(id)!, t);
      if (!plan) return false;
      p.m = plan.m;
      p.goal = { id, at: plan.arrive };
      p.fence = t;
      return true;
    };
    if (this.ground.at(t) && !pathClear(grid, p.m, t) && !(p.goal && interact(p.goal.id))) {
      const w = p.m.w?.p;
      const x = w ? w[w.length - 2]! : p.m.x;
      const y = w ? w[w.length - 1]! : p.m.y;
      const m = planMove(grid, p.m, cellOf(grid, Math.round(x / Q), Math.round(y / Q)), t);
      if (m) {
        p.m = m;
        p.goal = null;
        p.fence = t;
      }
    }
    if (p.goal && t >= p.goal.at) {
      const { id, at } = p.goal;
      p.goal = null;
      p.fence = Math.max(p.fence, at);
      p.m = settle(p.m, t);
      const here = cellAt(grid, p.m, t);
      // 流理台在路上移走了：追過去
      if (!atStation(grid, here, map.byId.get(id)!)) interact(id);
    }
    p.m = settle(p.m, t);
  }

  // ───────── 和伺服器對答案 ─────────

  /** 從快照的狀態出發，把之後的 tick 重跑一遍，得到「伺服器現在應該在哪裡」 */
  private replay(wire: ChefWire, snapTick: number): Plan {
    const to = this.tick;
    const m = motionOf(wire);
    const at = m.w ? arrivalTick(m.w) : snapTick;
    const p: Plan = {
      m: settle(m, snapTick),
      goal: wire.g && this.ground.map.byId.has(wire.g) ? { id: wire.g, at } : null,
      fence: m.w ? m.w.k : 0,
    };
    this.ground.at(snapTick);
    for (let t = Math.max(snapTick, to - MAX_CATCH_UP) + 1; t <= to; t++) this.step(p, t);
    this.ground.at(to);
    return p;
  }

  /**
   * 沒有待確認的改道時呼叫。結果相同就什麼都不動；不同就採用伺服器的，
   * 回傳畫面上的差距（格）。gentle = 不論差多遠都用滑的（暫停時）。
   */
  reconcile(wire: ChefWire, snapTick: number, tick: number, now: number, gentle = false): number {
    // 時鐘估得比伺服器慢時，快照可能來自「未來」：直接以快照的 tick 為準
    this.tick = Math.max(this.tick, snapTick);
    const p = this.replay(wire, snapTick);
    const mine = (this.next ?? this.plan).m;
    if (sameMotion(settle(mine, this.tick), settle(p.m, this.tick))) return 0;
    this.draw(tick, now);
    return this.change(p, tick, now, gentle ? Number.POSITIVE_INFINITY : NET.snapCells);
  }

  /** tick 被重設：照伺服器的狀態從頭來，從上一個畫格的位置滑過去 */
  rebase(wire: ChefWire, snapTick: number, tick: number, now: number): void {
    this.tick = Math.max(Math.floor(tick), snapTick);
    // 路線可能沒變，但 tick 變了，畫面上的位置一樣要銜接
    this.change(this.replay(wire, snapTick), tick, now, this.drawn ? Number.POSITIVE_INFINITY : 0);
  }

  /** 補送的意圖會被伺服器從多早開始算（上限 NET.backdateMaxMs） */
  static resendTick(k: number, tick: number, uplinkMs: number): number {
    return Math.max(k, Math.floor(tick + uplinkMs / TICK_MS) - BACKDATE_TICKS);
  }

  /** 此刻真正的位置（不含滑動），單位格 */
  spot(tick: number): { x: number; y: number } {
    const p = poseAt(this.plan.m, tick);
    return { x: p.x / Q, y: p.y / Q };
  }

  sample(tick: number, now: number): ChefPose {
    this.draw(tick, now);
    return this.pose;
  }

  private draw(tick: number, now: number): void {
    this.drawn = true;
    writePose(this.pose, settle(this.plan.m, tick), tick);
    this.glide.offset(now, this.pose);
  }
}
