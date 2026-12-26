import { abortAllDurableObjects, evictDurableObject, runDurableObjectAlarm } from 'cloudflare:test';
import { beforeAll, describe, expect, it } from 'vitest';
import { time } from '../../src/server/time.ts';
import { NET, ROOM, TICK_MS } from '../../src/shared/config.ts';
import type { ServerMsg } from '../../src/shared/protocol.ts';
import {
  Client,
  finish,
  gameOf,
  HOME,
  inside,
  LEVEL,
  migrate,
  newPlayer,
  newRoom,
  OPEN,
  pass,
  play,
  register,
  skip,
  sleep,
  stubOf,
  until,
} from './helpers.ts';

beforeAll(migrate);

type Snap = Extract<ServerMsg, { t: 'snap' }>;
const snaps = (c: Client) => c.log.filter((m): m is Snap => m.t === 'snap');
const tickOf = (code: string) => inside(code, (room) => room.flow?.game?.tick ?? -1);

/** 等伺服器走到某個 tick。沒變化時不會送快照，所以不能看客戶端收到的 k */
async function reach(code: string, tick: number): Promise<void> {
  const end = Date.now() + 3000;
  while ((await tickOf(code)) < tick) {
    if (Date.now() > end) throw new Error(`沒有走到 tick ${tick}`);
    await sleep(20);
  }
}

/** 開房、兩個人進房、開始一關 */
async function duo(): Promise<{ code: string; a: Client; b: Client }> {
  const code = await newRoom();
  const a = await Client.join(code, newPlayer('甲'));
  const b = await Client.join(code, newPlayer('乙'));
  await play(code, [a, b]);
  return { code, a, b };
}

describe('一局的流程', () => {
  it('今日菜單 → 遊戲；所有人的狀態與伺服器相同', async () => {
    const { code, a, b } = await duo();
    await reach(code, 5);
    expect(a.room).toMatchObject({ phase: 'playing', crew: 2, pause: null });
    expect(a.clock?.run).toBe(true);
    b.send({ t: 'pause', on: true });
    await until(() => a.room?.pause && b.room?.pause, '暫停');
    await a.ping();
    await b.ping();
    const truth = await gameOf(code);
    expect(Object.fromEntries(a.entities)).toEqual(truth);
    expect(Object.fromEntries(b.entities)).toEqual(truth);
    expect(Object.keys(truth)).toEqual(expect.arrayContaining(['c0', 'c1', 'g']));
  });

  /** 四個人都在看今日菜單；a 是房主 */
  const reading = async () => {
    const code = await newRoom();
    const all: Client[] = [];
    for (let i = 0; i < 4; i++) all.push(await Client.join(code, newPlayer()));
    all[0]!.send({ t: 'start' });
    for (const c of all) await c.phase('loading');
    return { code, all, a: all[0]!, d: all[3]! };
  };

  it('只有房主能進今日菜單，房主自己按「看好了」也不會先開', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    b.send({ t: 'start' });
    await b.ping();
    expect(a.room?.phase).toBe('lobby');
    a.send({ t: 'start' });
    await b.phase('loading');
    a.send({ t: 'loaded' });
    a.send({ t: 'start' });
    await a.ping();
    expect(a.room?.phase).toBe('loading');
    b.send({ t: 'loaded' });
    await a.phase('playing'); // 最後一個人按完直接開工，不倒數
    expect(a.clock?.run).toBe(true);
  });

  it('四個人只有三個看好了：等再久也不開始，第四個按了才開始', async () => {
    const { all, a, d } = await reading();
    for (const c of all.slice(0, 3)) c.send({ t: 'loaded' });
    await until(() => d.room!.seats.filter((s) => s.loaded).length === 3, '三個人看好了');
    for (let i = 0; i < 30; i++) await pass(10_000, all);
    expect(a.room?.phase).toBe('loading');
    expect(a.entities.get('g')).toBeDefined();
    d.send({ t: 'loaded' });
    for (const c of all) await c.phase('playing');
  });

  it('還沒按的人斷線就不等他，直接開始；他回來跟著進場', async () => {
    const { code, all, a, d } = await reading();
    for (const c of all.slice(0, 3)) c.send({ t: 'loaded' });
    await until(() => a.room!.seats.filter((s) => s.loaded).length === 3, '三個人看好了');
    d.close();
    await a.phase('playing');
    expect(a.room?.crew).toBe(4);
    const back = await Client.join(code, d.player, d.seat);
    expect(back.room?.phase).toBe('playing');
    expect(back.seatInfo(back.me)?.wait).toBeFalsy();
    await until(() => back.entities.has(`c${back.me}`), '在場上');
  });

  it('按過再斷線，回來不用重按；大家都斷線也不會自己開始', async () => {
    const { code, all, a, d } = await reading();
    d.send({ t: 'loaded' });
    await until(() => a.seatInfo(d.me)?.loaded, 'd 看好了');
    // 按過的人先走，不然剩他一個就會開始
    for (const c of [d, ...all.slice(0, 3)]) {
      c.close();
      await sleep(50);
    }
    expect(await inside(code, (r) => r.data!.seats.some((s) => s.on))).toBe(false);
    expect(await inside(code, (r) => r.data!.phase)).toBe('loading');
    const back = await Client.join(code, a.player, a.seat);
    expect(back.room?.phase).toBe('loading');
    expect(back.seatInfo(d.me)?.loaded).toBe(true);
    back.send({ t: 'loaded' });
    await back.phase('playing');
  });

  it('大家都斷線很久，今日菜單就收掉回大廳', async () => {
    const { code, all } = await reading();
    for (const c of all) c.close();
    await sleep(100);
    expect(await inside(code, (r) => r.data!.emptySince)).not.toBeNull();
    skip(NET.emptyPauseMs + 1000);
    await inside(code, (r) => r.commit());
    expect(await inside(code, (r) => r.data!.phase)).toBe('lobby');
  });

  it('有人一直不按：房主可以帶大家回去選別關', async () => {
    const { all, a, d } = await reading();
    d.send({ t: 'quit' });
    await d.ping();
    expect(a.room?.phase).toBe('loading');
    a.send({ t: 'quit' });
    for (const c of all) await c.phase('lobby');
  });

  it('只能選已解鎖的關卡', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    a.send({ t: 'pick', level: HOME[0]! });
    a.send({ t: 'pick', level: LEVEL });
    await a.ping();
    expect(a.room?.level).toBe(HOME[0]);
    await inside(code, (room) => {
      room.data!.progress[a.player.id]!.fails[HOME[0]!] = 2;
    });
    a.send({ t: 'pick', level: LEVEL });
    a.send({ t: 'ready', on: true });
    await until(() => a.room?.level === LEVEL, '選到');
    expect(a.room?.unlocked).toHaveLength(OPEN.length + 1);
  });

  it('意圖冪等：重送同一個序號不會做兩次，走不到會告訴本人', async () => {
    const { code, a, b } = await duo();
    const cell = await inside(code, (room) => {
      const { map } = room.flow!.game!;
      return { spawn: map.spawns[1]!, wall: map.stations.find((s) => s.kind === 'counter')!.cell };
    });
    a.send({ t: 'mv', s: 1, k: a.k, c: cell.spawn });
    await until(() => a.ack === 1, 'ack 1');
    const before = a.entities.get('c0');
    a.send({ t: 'mv', s: 1, k: a.k, c: 0 });
    a.send({ t: 'it', s: 1, k: a.k, id: 's0' });
    await a.ping();
    await sleep(120);
    const chef = await inside(code, (room) => room.flow!.game!.chefs.get(0)!);
    expect(chef.goal).toBeNull();
    expect(before).toMatchObject({ w: expect.anything() });
    expect(a.ack).toBe(1);
    // 牆角的檯面站不到旁邊
    a.send({ t: 'it', s: 2, k: a.k, id: 's0' });
    await until(() => a.events.some((e) => e.e === 'nope'), 'nope');
    expect(a.events.find((e) => e.e === 'nope')).toMatchObject({ seat: 0, x: { why: 'far' } });
    await b.ping();
    expect(b.events.some((e) => e.e === 'nope')).toBe(false);
    expect(a.ack).toBe(2);
  });

  it('執行意圖前先走到現在：客戶端估計的起點不會被夾住', async () => {
    const { code } = await duo();
    await reach(code, 5);
    const target = await inside(code, (r) => r.flow!.game!.map.spawns[3]!);
    // 在同一段同步程式裡讓時間過了 3 個 tick、計時器來不及跑，馬上收到意圖
    const { claimed, started, behind } = await inside(code, async (r, state) => {
      const game = r.flow!.game!;
      const { clock, epoch } = r.data!;
      const behind = game.tick;
      skip(3 * TICK_MS);
      const claimed = clock.k + Math.floor((time.now() - epoch - clock.at) / TICK_MS);
      const ws = state.getWebSockets().find((w) => w.deserializeAttachment()?.seat === 0);
      await r.webSocketMessage(ws!, JSON.stringify({ t: 'mv', s: 1, k: claimed, c: target }));
      return { claimed, started: game.chefs.get(0)!.m.w!.k, behind };
    });
    expect(claimed).toBeGreaterThan(behind);
    expect(started).toBe(claimed);
  });

  it('斷線時角色停在斷線那一刻，不是上一次計時器跑的那一刻', async () => {
    const { code } = await duo();
    await reach(code, 5);
    const { due, off } = await inside(code, async (r, state) => {
      const { clock, epoch } = r.data!;
      skip(3 * TICK_MS);
      const due = clock.k + Math.floor((time.now() - epoch - clock.at) / TICK_MS);
      const ws = state.getWebSockets().find((w) => w.deserializeAttachment()?.seat === 1);
      await r.webSocketClose(ws!);
      return { due, off: r.flow!.game!.chefs.get(1)!.off };
    });
    expect(off).toBe(due);
  });

  it('換了頁面重新進來：第一個快照告訴客戶端序號要接在哪裡', async () => {
    const { code, a } = await duo();
    a.send({ t: 'ac', s: 41, k: a.k, on: true });
    await until(() => a.ack === 41, 'ack');
    await a.close();
    const back = await Client.join(code, a.player);
    await until(() => snaps(back).length > 0, '快照');
    expect(snaps(back)[0]).toMatchObject({ f: 1, a: 41 });
    expect(back.log[0]!.t).toBe('welcome');
  });

  it('中途加入：先等待，開始時的人數不變', async () => {
    const { code, a } = await duo();
    const c = await Client.join(code);
    await c.ping();
    await a.ping();
    expect(a.entities.has('c2')).toBe(false);
    expect(c.entities.has('c2')).toBe(false);
    expect(c.seatInfo(c.me)?.wait).toBe(true);
    expect(a.room).toMatchObject({ crew: 2, phase: 'playing' });
  });

  it('playing 中新玩家加入：不得上場，開局人數與星線不變，並進入等待', async () => {
    const { code, a, b } = await duo();
    const before = await inside(code, (r) => ({
      crew: r.flow!.game!.crew,
      chefs: [...r.flow!.game!.chefs.keys()].sort((x, y) => x - y),
      marks: r.flow!.game!.marks,
    }));
    expect(before.crew).toBe(2);
    expect(before.chefs).toEqual([0, 1]);

    const c = await Client.join(code, newPlayer('丙'));
    await c.ping();
    await a.ping();
    await b.ping();

    const after = await inside(code, (r) => ({
      crew: r.flow!.game!.crew,
      chefs: [...r.flow!.game!.chefs.keys()].sort((x, y) => x - y),
      marks: r.flow!.game!.marks,
      runCrew: r.data!.run!.crew,
    }));
    expect(c.room).toMatchObject({ phase: 'playing', crew: 2 });
    expect(a.room).toMatchObject({ phase: 'playing', crew: 2 });
    expect(after).toEqual({ ...before, runCrew: 2 });
    expect(a.entities.has(`c${c.me}`)).toBe(false);
    expect(c.entities.has(`c${c.me}`)).toBe(false);
    expect(c.seatInfo(c.me)?.wait).toBe(true);
    expect(a.seatInfo(c.me)?.wait).toBe(true);

    const spawn = await inside(code, (r) => r.flow!.game!.map.spawns[0]!);
    c.send({ t: 'mv', s: 1, k: c.k, c: spawn });
    await c.ping();
    expect(await inside(code, (r) => r.flow!.game!.chefs.has(c.me))).toBe(false);
  });

  it('開局時已在場的玩家斷線後於 playing 重連：回到原座位繼續玩', async () => {
    const { code, a, b } = await duo();
    await b.close();
    await until(() => a.seatInfo(1)?.on === false, '離線');
    const back = await Client.join(code, b.player, b.seat);
    expect(back.me).toBe(1);
    expect(back.room).toMatchObject({ phase: 'playing', crew: 2, pause: null });
    expect(back.seatInfo(1)?.wait).toBeFalsy();
    expect(await inside(code, (r) => r.flow!.game!.chefs.has(1))).toBe(true);
    expect(await inside(code, (r) => r.flow!.game!.chefs.get(1)!.off)).toBeNull();
    const spawn = await inside(code, (r) => r.flow!.game!.map.spawns[2]!);
    back.send({ t: 'mv', s: 1, k: back.k, c: spawn });
    await until(() => back.ack === 1, '重連後仍可操作');
  });

  it('這一關結束後，等待中的玩家下一關可以上場', async () => {
    const { code, a, b } = await duo();
    const c = await Client.join(code, newPlayer('丙'));
    await c.ping();
    await finish(code, [a, b, c], 0);
    expect(c.room?.phase).toBe('result');
    expect(c.seatInfo(c.me)?.wait).toBeFalsy();
    a.send({ t: 'again' });
    await a.phase('loading');
    for (const p of [a, b, c]) p.send({ t: 'loaded' });
    await a.phase('playing');
    expect(a.room).toMatchObject({ phase: 'playing', crew: 3 });
    expect(c.seatInfo(c.me)?.wait).toBeFalsy();
    await until(() => a.entities.has(`c${c.me}`) && c.entities.has(`c${c.me}`), '下一關上場');
  });

  it('四人局有人離開後新人補位：不得 resume 舊角色，斷線補償繼續', async () => {
    const code = await newRoom();
    const crew = [
      await Client.join(code),
      await Client.join(code),
      await Client.join(code),
      await Client.join(code),
    ];
    await play(code, crew);
    crew[3]!.send({ t: 'leave' });
    await until(() => crew[0]!.seatInfo(3)?.on === false, '丁離開');
    expect(await inside(code, (r) => r.flow!.game!.chefs.get(3)!.off)).not.toBeNull();
    await pass(11_000, [crew[0]!, crew[1]!, crew[2]!]);
    await reach(code, (await tickOf(code)) + 1);
    const before = await inside(code, (r) => ({
      off: r.flow!.game!.chefs.get(3)!.off,
      online: [...r.flow!.game!.chefs.values()].filter((c) => c.off === null).length,
      shortSince: (r.flow!.game as unknown as { shortSince: number | null }).shortSince,
    }));
    expect(before.online).toBe(3);
    expect(before.shortSince).not.toBeNull();

    const late = await Client.join(code, newPlayer('戊'));
    await late.ping();
    await crew[0]!.ping();
    expect(late.me).toBe(3);
    expect(late.seatInfo(3)?.wait).toBe(true);
    const after = await inside(code, (r) => ({
      off: r.flow!.game!.chefs.get(3)!.off,
      online: [...r.flow!.game!.chefs.values()].filter((c) => c.off === null).length,
      shortSince: (r.flow!.game as unknown as { shortSince: number | null }).shortSince,
    }));
    expect(after.off).not.toBeNull();
    expect(after.online).toBe(3);
    expect(after.shortSince).toBe(before.shortSince);
  });

  it('開局成員都主動離開：等待中的新人立刻回大廳，不用再等 60 秒', async () => {
    const { code, a, b } = await duo();
    const c = await Client.join(code, newPlayer('丙'));
    await c.ping();
    a.send({ t: 'leave' });
    b.send({ t: 'leave' });
    await c.phase('lobby', 2000);
    expect(c.room?.phase).toBe('lobby');
    expect(c.seatInfo(c.me)?.wait).toBeFalsy();
  });

  it('原成員都斷線時等待者不能當房主踢人；原隊友仍可重連', async () => {
    const { code, a, b } = await duo();
    const c = await Client.join(code, newPlayer('丙'));
    await c.ping();
    await a.close();
    await b.close();
    await until(() => c.room?.pause?.why === 'empty', '沒有本局成員');
    expect(c.room?.host).not.toBe(c.me);
    c.send({ t: 'kick', seat: 1 });
    await c.ping();
    expect(await inside(code, (r) => r.data!.seats.some((s) => s.i === 1 && s.pid === b.player.id))).toBe(
      true,
    );
    const back = await Client.join(code, b.player, b.seat);
    expect(back.me).toBe(1);
    expect(back.seatInfo(1)?.wait).toBeFalsy();
    expect(back.error).toBeNull();
  });

  it('清掉儲存空間後靠座位憑證接回：仍是本局成員，可以繼續玩', async () => {
    const { code, b } = await duo();
    await b.close();
    const back = await Client.join(code, await register(), b.seat);
    expect(back.me).toBe(b.me);
    expect(back.seatInfo(back.me)?.wait).toBeFalsy();
    expect(await inside(code, (r) => r.flow!.game!.chefs.get(back.me)!.off)).toBeNull();
    const spawn = await inside(code, (r) => r.flow!.game!.map.spawns[2]!);
    back.send({ t: 'mv', s: 1, k: back.k, c: spawn });
    await until(() => back.ack === 1, '接回後仍可操作');
  });

  it('開局成員連清兩次儲存空間接回：starterOf 仍認得是原開局成員', async () => {
    const { code, b } = await duo();
    await b.close();
    const back1 = await Client.join(code, await register(), b.seat);
    expect(back1.me).toBe(b.me);
    expect(back1.seatInfo(back1.me)?.wait).toBeFalsy();
    await back1.close();
    const back2 = await Client.join(code, await register(), back1.seat);
    expect(back2.me).toBe(b.me);
    expect(back2.seatInfo(back2.me)?.wait).toBeFalsy();
    expect(await inside(code, (r) => r.flow!.game!.chefs.get(back2.me)!.off)).toBeNull();
    const spawn = await inside(code, (r) => r.flow!.game!.map.spawns[2]!);
    back2.send({ t: 'mv', s: 1, k: back2.k, c: spawn });
    await until(() => back2.ack === 1, '第二次接回後仍可操作');
  });

  it('等下一關的人送的表情不會廣播給場上的人；在場的人照常廣播', async () => {
    const { code, a, b } = await duo();
    const late = await Client.join(code, newPlayer('晚到'));
    await late.ping();
    expect(late.seatInfo(late.me)?.wait).toBe(true);
    late.send({ t: 'emote', id: 0 });
    await late.ping();
    await a.ping();
    await b.ping();
    expect(a.log.some((m) => m.t === 'emote' && m.seat === late.me)).toBe(false);
    expect(b.log.some((m) => m.t === 'emote' && m.seat === late.me)).toBe(false);

    a.send({ t: 'emote', id: 1 });
    await until(
      () => b.log.some((m) => m.t === 'emote' && m.seat === a.me && m.id === 1),
      '場上表情照常廣播',
    );
  });

  it('不在等待中的座位省略 wait 欄位（不送 wait: false）', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('甲'));
    expect(Object.hasOwn(a.seatInfo(a.me)!, 'wait')).toBe(false);
    const b = await Client.join(code, newPlayer('乙'));
    await play(code, [a, b]);
    expect(Object.hasOwn(a.seatInfo(a.me)!, 'wait')).toBe(false);
    expect(Object.hasOwn(a.seatInfo(b.me)!, 'wait')).toBe(false);
    const late = await Client.join(code, newPlayer('丙'));
    await late.ping();
    expect(late.seatInfo(late.me)?.wait).toBe(true);
    expect(Object.hasOwn(late.seatInfo(a.me)!, 'wait')).toBe(false);
  });

  it('開局時大廳裡已離線的人回來：先等待，不算進本局', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('甲'));
    const b = await Client.join(code, newPlayer('乙'));
    const c = await Client.join(code, newPlayer('丙'));
    await c.close();
    await until(() => a.seatInfo(c.me)?.on === false, '丙離線');
    await play(code, [a, b]);
    expect(a.room?.crew).toBe(2);
    const back = await Client.join(code, c.player, c.seat);
    await back.ping();
    await a.ping();
    expect(back.me).toBe(c.me);
    expect(back.seatInfo(back.me)?.wait).toBe(true);
    expect(a.room?.crew).toBe(2);
    expect(await inside(code, (r) => r.flow!.game!.chefs.has(back.me))).toBe(false);
  });

  it('看今日菜單時才加入的人：先等待，不擋大家開始也不上場', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    await inside(code, (room) => {
      room.data!.level = LEVEL;
      const stars = Object.fromEntries(HOME.map((id) => [id, 1]));
      for (const p of Object.values(room.data!.progress)) Object.assign(p.stars, stars);
    });
    a.send({ t: 'start' });
    await a.phase('loading');
    const loadingGuest = await Client.join(code, newPlayer('載入中'));
    await loadingGuest.ping();
    expect(loadingGuest.seatInfo(loadingGuest.me)?.wait).toBe(true);
    a.send({ t: 'loaded' });
    b.send({ t: 'loaded' });
    await a.phase('playing');
    expect(a.room).toMatchObject({ phase: 'playing', crew: 2 });
    expect(loadingGuest.seatInfo(loadingGuest.me)?.wait).toBe(true);
    expect(await inside(code, (r) => [...r.flow!.game!.chefs.keys()].sort((x, y) => x - y))).toEqual([0, 1]);
  });

  it('沒變化就不送；每 2 秒一份完整快照', async () => {
    const { a, b } = await duo();
    await sleep(200);
    const from = snaps(a).length;
    await sleep(500);
    expect(snaps(a).length - from).toBeLessThan(3);
    await b.ping();
    await until(() => snaps(a).filter((m) => m.f).length >= 2, '完整快照');
    a.log.length = 0;
    a.send({ t: 'sync' });
    await until(() => snaps(a).some((m) => m.f === 1), 'sync 之後的完整快照');
  });

  it('客戶端太久沒確認快照就停送差異，追上後補完整快照', async () => {
    const { code, a, b } = await duo();
    await reach(code, 3);
    // 只回報很舊的 tick：代表快照都卡在路上
    const stuck = async () => {
      a.send({ t: 'ping', c: 0, k: 0 });
      await b.ping();
    };
    for (let i = 0; i < 4; i++) {
      skip(2000);
      await stuck();
      await sleep(60);
    }
    const n = snaps(a).length;
    b.send({ t: 'mv', s: 1, k: b.k, c: await inside(code, (r) => r.flow!.game!.map.spawns[2]!) });
    await until(() => b.ack === 1, 'b 收到');
    await sleep(150);
    expect(snaps(a).length).toBe(n);
    await a.ping();
    await until(() => snaps(a).length > n, '恢復');
    expect(snaps(a)[n]!.f).toBe(1);
  });

  it('再來一次：每個人都要重新按「看好了」；房主可以回大廳', async () => {
    const { code, a, b } = await duo();
    await finish(code, [a, b], 0);
    const first = a.room!.result!.run;
    b.send({ t: 'again' });
    await b.ping();
    expect(a.room?.phase).toBe('result');
    a.send({ t: 'again' });
    await b.phase('loading');
    a.send({ t: 'loaded' });
    await a.ping();
    expect(a.room?.phase).toBe('loading');
    b.send({ t: 'loaded' });
    await a.phase('playing');
    expect(a.room?.result).toBeUndefined();
    await finish(code, [a, b], 0);
    expect(a.room!.result!.run).not.toBe(first);
    a.send({ t: 'quit' });
    await b.phase('lobby');
    await until(() => b.entities.size === 0, '清空');
  });
});

describe('暫停', () => {
  it('任何人可暫停與繼續；繼續前倒數；暫停時的意圖不執行', async () => {
    const { code, a, b } = await duo();
    b.send({ t: 'pause', on: true });
    await until(() => a.room?.pause, '暫停');
    expect(a.room?.pause).toEqual({ why: 'user', seats: [1] });
    await a.ping();
    expect(a.clock?.run).toBe(false);
    const tick = await tickOf(code);
    a.send({ t: 'mv', s: 1, k: a.k, c: await inside(code, (r) => r.flow!.game!.map.spawns[3]!) });
    await until(() => a.ack === 1, '仍然確認序號');
    expect(await inside(code, (r) => r.flow!.game!.chefs.get(0)!.m.w)).toBeNull();
    await pass(30_000, [a, b]);
    expect(await tickOf(code)).toBe(tick);

    a.send({ t: 'pause', on: false });
    await until(() => a.room?.pause?.resumeAt, '倒數');
    b.send({ t: 'pause', on: true }); // 倒數中又按暫停
    await until(() => a.room?.pause && !a.room.pause.resumeAt, '再次暫停');
    b.send({ t: 'pause', on: false });
    await until(() => a.room?.pause?.resumeAt, '倒數');
    const resumeAt = a.room!.pause!.resumeAt!;
    skip(ROOM.resumeMs);
    await a.ping();
    await until(() => a.room?.pause === null, '繼續');
    expect(a.clock).toMatchObject({ k: tick, at: resumeAt, run: true });
    await reach(code, tick + 1);
  });
});

describe('斷線（ADR-0008）', () => {
  it('按了暫停就沒人理：十分鐘後回選關，不會一直開著', async () => {
    const code = await newRoom();
    const [a, b] = [await Client.join(code), await Client.join(code)];
    await play(code, [a, b]);
    a.send({ t: 'pause', on: true });
    await until(() => b.room?.pause, '暫停');
    await pass(60_000, [a, b]);
    // 繼續過就重新算
    b.send({ t: 'pause', on: false });
    await b.ping();
    a.send({ t: 'pause', on: true });
    await a.ping();
    await pass(NET.userPauseMs - 5000, [a, b]);
    expect(a.room?.phase).toBe('playing');
    await pass(5000, [a, b]);
    await a.phase('lobby');
  }, 20_000);

  it('按了暫停、手機自己關螢幕：照暫停的十分鐘算，不是沒人在的 60 秒', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    await play(code, [a]);
    a.send({ t: 'pause', on: true });
    await until(() => a.room?.pause?.why === 'user', '暫停');
    await a.close();
    await inside(code, () => {});
    skip(NET.userPauseMs - 60_000);
    await runDurableObjectAlarm(stubOf(code));
    expect(await inside(code, (r) => r.data!.phase)).toBe('playing');
    // 回來還是停著，自己按繼續才開始
    const back = await Client.join(code, a.player, a.seat);
    await until(() => back.room?.pause?.why === 'user', '維持手動暫停');
    expect(back.room?.pause).toMatchObject({ why: 'user' });
    expect(back.room?.pause?.resumeAt).toBeUndefined();
    await back.close();
    skip(62_000);
    await runDurableObjectAlarm(stubOf(code));
    expect(await inside(code, (r) => r.data!.phase)).toBe('lobby');
  }, 20_000);

  it('遊戲邏輯一直出錯：回到大廳，不會整個房間卡死', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    await play(code, [a]);
    await inside(code, (room) => {
      room.flow!.game!.step = () => {
        throw new Error('故意弄壞');
      };
    });
    await a.phase('lobby', 5000);
    a.send({ t: 'start' });
    await a.phase('loading');
  }, 15_000);

  it('兩人中一人斷線：時間照走，角色停住；回來接著玩', async () => {
    const { code, a, b } = await duo();
    b.send({ t: 'mv', s: 1, k: b.k, c: await inside(code, (r) => r.flow!.game!.map.spawns[2]!) });
    await b.close();
    await until(() => a.seatInfo(1)?.on === false, '離線');
    expect(a.room?.pause).toBeNull();
    const tick = await tickOf(code);
    await sleep(300);
    expect(await tickOf(code)).toBeGreaterThan(tick + 3);
    expect(await inside(code, (r) => r.flow!.game!.chefs.get(1)!.off)).not.toBeNull();
    const back = await Client.join(code, b.player, b.seat);
    expect(back.me).toBe(1);
    expect(back.room).toMatchObject({ phase: 'playing', pause: null });
    expect(await inside(code, (r) => r.flow!.game!.chefs.get(1)!.off)).toBeNull();
  });

  it('連線看起來還在但很久沒聲音：當作離線，再有訊息就恢復', async () => {
    const { a, b } = await duo();
    skip(6000);
    await a.ping();
    skip(5000);
    await a.ping();
    await until(() => a.seatInfo(1)?.on === false, '乙沒聲音');
    await b.ping();
    await until(() => a.seatInfo(1)?.on === true, '乙回來');
  });

  it('沒有人連著就暫停，有人回來倒數後繼續', async () => {
    const { code, a, b } = await duo();
    await a.close();
    await b.close();
    const pause = () => inside(code, (r) => r.data!.pause);
    expect(await pause()).toEqual({ why: 'empty', seats: [] });
    const tick = await tickOf(code);
    skip(NET.emptyPauseMs - 5000);
    const back = await Client.join(code, b.player, b.seat);
    expect(back.room?.pause).toMatchObject({ why: 'empty' });
    await until(() => back.room?.pause?.resumeAt, '倒數');
    expect(await tickOf(code)).toBe(tick);
    skip(ROOM.resumeMs);
    await back.ping();
    await until(() => back.room?.pause === null, '繼續');
    await reach(code, tick + 1);
    expect(back.room?.phase).toBe('playing');
  });

  it('全員切到背景也算沒有人；超過 60 秒這關結束、不留結果', async () => {
    const { code, a, b } = await duo();
    a.send({ t: 'away', on: true });
    b.send({ t: 'away', on: true });
    await b.ping();
    expect(a.room?.pause).toBeNull();
    skip(NET.awayGraceMs);
    await a.ping();
    await until(() => a.room?.pause?.why === 'empty', '暫停');
    await pass(NET.emptyPauseMs, [a]);
    await a.phase('lobby');
    expect(a.room?.result).toBeUndefined();
    expect(await inside(code, (_, state) => state.storage.kv.get('game'))).toBeUndefined();
    a.send({ t: 'away', on: false });
    await until(() => a.seatInfo(0)?.on, '回來時在大廳');
  });

  it("'wait' 模式：斷線就等；其他人可以選擇不等", async () => {
    const mode = ROOM as { onDisconnect: 'continue' | 'wait' };
    mode.onDisconnect = 'wait';
    try {
      const { code, a, b } = await duo();
      await b.close();
      await until(() => a.room?.pause?.why === 'wait', '等乙');
      expect(a.room?.pause?.seats).toEqual([1]);
      a.send({ t: 'skip' });
      await until(() => a.room?.pause?.resumeAt, '不等了');
      skip(ROOM.resumeMs);
      await a.ping();
      await until(() => a.room?.pause === null, '繼續');
      const back = await Client.join(code, b.player, b.seat);
      await back.close();
      await until(() => a.room?.pause?.why === 'wait', '又斷線：重新等');
      await pass(NET.emptyPauseMs, [a]);
      await until(() => a.room?.pause?.resumeAt, '等太久就不等了');
    } finally {
      mode.onDisconnect = 'continue';
    }
  });
});

describe('房間重啟', () => {
  /** 模擬機器故障或更新程式：記憶體全部消失，只剩儲存空間 */
  const crash = () => abortAllDurableObjects();

  it('遊戲中當機：連線斷掉，回來的人從最近的存檔接著玩', async () => {
    const { code, a, b } = await duo();
    await reach(code, 6);
    await inside(code, (r) => {
      const game = r.flow!.game!;
      while (game.tick < 400) game.step(); // 走遠一點，觸發定期存檔
      Object.assign(game, { score: 45 });
      const { clock } = r.data!;
      r.data!.clock = { ...clock, k: game.tick, at: time.now() - r.data!.epoch };
    });
    await reach(code, 410);
    await crash();
    const back = await Client.join(code, a.player, a.seat);
    expect(back.me).toBe(0);
    expect(back.room?.phase).toBe('playing');
    await until(() => back.room?.pause?.resumeAt, '倒數繼續');
    expect(back.k).toBeGreaterThanOrEqual(400);
    expect(back.entities.get('g')).toMatchObject({ score: 45 });
    skip(ROOM.resumeMs);
    await back.ping();
    await until(() => back.room?.pause === null, '繼續');
    await reach(code, 405);
    expect(back.room?.seats.map((s) => s.on)).toEqual([true, false]);
    // 時鐘重新對過，客戶端拿到的和伺服器一致
    expect(back.clock).toEqual((await inside(code, (r) => r.data))!.clock);
    await Client.join(code, b.player, b.seat);
    await until(() => back.seatInfo(1)?.on, '乙也回來');
  });

  it('當機後沒有人回來：鬧鐘會結束這關', async () => {
    const { code } = await duo();
    await crash();
    expect(await runDurableObjectAlarm(stubOf(code))).toBe(true); // 醒來發現沒人，開始等 60 秒
    expect(await inside(code, (r) => r.data?.pause?.why)).toBe('empty');
    skip(NET.emptyPauseMs + 1000);
    await crash();
    expect(await runDurableObjectAlarm(stubOf(code))).toBe(true);
    expect(await inside(code, (r) => r.data?.phase)).toBe('lobby');
  });

  it('結算畫面休眠後，連線、結果、名次都還在', async () => {
    const { code, a, b } = await duo();
    await finish(code, [a, b], 500);
    const { result } = a.room!;
    await evictDurableObject(stubOf(code));
    b.send({ t: 'look', name: '改名', look: b.room!.seats[1]!.look });
    await until(() => a.seatInfo(1)?.name === '改名', '醒來');
    expect(a.room).toMatchObject({ phase: 'result', host: 0, result });
    a.send({ t: 'again' });
    await b.phase('loading');
  });

  it('存檔壞掉不會讓房間打不開', async () => {
    const { code, a } = await duo();
    await inside(code, (_, state) => state.storage.kv.put('game', '{"v":0}'));
    await crash();
    const back = await Client.join(code, a.player, a.seat);
    expect(back.room?.phase).toBe('lobby');
  });

  it('計時器落後太多時重新對時，不快轉', async () => {
    const { code, a } = await duo();
    await reach(code, 4);
    const tick = await tickOf(code);
    skip(4000);
    await a.ping();
    const now = await tickOf(code);
    expect(now - tick).toBeLessThan(40);
    const { clock } = (await inside(code, (r) => r.data))!;
    await until(() => a.clock?.at === clock.at, '廣播新的時鐘');
    expect(clock.at / TICK_MS).toBeGreaterThan(0);
  });
});
