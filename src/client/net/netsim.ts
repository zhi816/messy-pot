import type { NetCondition } from '../contract.ts';
import { browserTimers, type Timers } from './env.ts';
import type { Wire, WireFactory } from './wire.ts';

/**
 * 弱網路模擬器：包在連線外面，兩個方向各自加延遲、抖動、遺失與整段卡住。
 *
 * WebSocket 走 TCP，封包不會真的不見：掉了就等重傳，後面的資料也跟著排隊（head-of-line blocking）。
 * 所以「遺失」在這裡是「這則訊息晚一個重傳逾時才到，而且後面的都不能超車」，順序永遠不變。
 */
export interface NetSim {
  wrap(inner: WireFactory): WireFactory;
  /** 立刻切斷目前的連線（兩端都會知道）；新的連線不受影響 */
  cut(): void;
  /** 接下來 ms 毫秒什麼都過不去，之後一次湧進來 */
  freeze(ms: number): void;
  /** 換網路：目前的連線變成殭屍，看起來還開著但什麼都不會到；新的連線正常 */
  strand(): void;
  /** true = 沒有網路：現有連線變殭屍，新的連線也連不上 */
  offline(on: boolean): void;
  /** 傳了幾個字元、模擬了幾次遺失 */
  readonly stats: { up: number; down: number; lost: number };
}

/** 重傳逾時的下限；實際值再加一個往返 */
const RTO_MS = 200;
/** 連線要幾個單程才打得開：TCP、TLS 1.3、HTTP 升級各一次往返 */
const HANDSHAKE_TRIPS = 6;

/** 固定種子的亂數（mulberry32），同一個種子永遠得到同一段網路 */
export function seeded(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

interface Link {
  /** 殭屍：排隊中的和之後的東西都不會到 */
  dead: boolean;
  drop(): void;
}

export function createNetSim(cond: NetCondition, opts: { seed?: number; timers?: Timers } = {}): NetSim {
  const timers = opts.timers ?? browserTimers;
  const random = opts.seed === undefined ? () => timers.random() : seeded(opts.seed);
  const stats = { up: 0, down: 0, lost: 0 };
  const links = new Set<Link>();
  const born = timers.now();
  let frozenUntil = 0;
  let isOffline = false;

  const trip = () => Math.max(0, cond.delay + (random() * 2 - 1) * cond.jitter);

  /** 整段卡住期間到達的東西，延到卡完才到 */
  const afterStall = (at: number): number => {
    if (cond.stallEvery <= 0 || cond.stallFor <= 0) return at;
    const phase = (at - born) % cond.stallEvery;
    return phase >= cond.stallEvery - cond.stallFor ? at + cond.stallEvery - phase : at;
  };

  /** 一個方向的有序佇列 */
  const lane = (link: Link) => {
    const queue: { at: number; fn: () => void }[] = [];
    let lastAt = 0;
    let armed = false;
    const pump = () => {
      armed = false;
      while (queue.length > 0 && !link.dead) {
        // freeze() 可能在排隊之後才發生，所以送達前再確認一次
        const wait = Math.max(queue[0]!.at, frozenUntil) - timers.now();
        if (wait > 0) {
          armed = true;
          timers.set(pump, wait);
          return;
        }
        queue.shift()!.fn();
      }
    };
    return (fn: () => void, extra = 0) => {
      let at = timers.now() + trip() + extra;
      for (let rto = RTO_MS + cond.delay * 2; random() < cond.loss; rto *= 2) {
        at += rto;
        stats.lost++;
      }
      lastAt = Math.max(lastAt, afterStall(at));
      queue.push({ at: lastAt, fn });
      if (armed) return;
      armed = true;
      timers.set(pump, lastAt - timers.now());
    };
  };

  const wrap =
    (inner: WireFactory): WireFactory =>
    (url, on) => {
      let wire: Wire | null = null;
      /** 上層已經不聽了（自己關閉或已通知斷線） */
      let ended = false;
      const release = () => {
        link.dead = true;
        links.delete(link);
        wire?.close();
      };
      const drop = () => {
        release();
        if (ended) return;
        ended = true;
        on.close();
      };
      const link: Link = { dead: isOffline, drop };
      links.add(link);
      const up = lane(link);
      const down = lane(link);
      // 沒有網路時連線請求石沉大海：不會成功也不會馬上失敗，由上層的逾時處理
      let handshake = 0;
      for (let i = 1; i < HANDSHAKE_TRIPS; i++) handshake += trip();
      up(() => {
        wire = inner(url, {
          open: () => {
            if (!ended) on.open();
          },
          message: (data) => {
            stats.down += data.length;
            down(() => {
              if (!ended) on.message(data);
            });
          },
          close: () => down(drop),
        });
      }, handshake);
      return {
        send(data) {
          if (ended) return;
          stats.up += data.length;
          up(() => wire?.send(data));
        },
        close() {
          if (ended) return;
          ended = true;
          // 還沒連上就取消；連上了就讓先前送出的東西（例如 leave）先到
          if (wire) up(release);
          else release();
        },
      };
    };

  return {
    wrap,
    stats,
    cut: () => {
      for (const link of [...links]) link.drop();
    },
    freeze: (ms) => {
      frozenUntil = Math.max(frozenUntil, timers.now() + ms);
    },
    strand: () => {
      for (const link of links) link.dead = true;
    },
    offline: (on) => {
      isOffline = on;
      if (on) for (const link of links) link.dead = true;
    },
  };
}
