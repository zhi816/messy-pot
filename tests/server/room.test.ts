import { evictDurableObject, runDurableObjectAlarm } from 'cloudflare:test';
import { env } from 'cloudflare:workers';
import { beforeAll, describe, expect, it } from 'vitest';
import { SERVER } from '../../src/server/config.ts';
import { NET, ROOM } from '../../src/shared/config.ts';
import {
  api,
  Client,
  finish,
  gameOf,
  HOME,
  inside,
  migrate,
  newPlayer,
  newRoom,
  OPEN,
  pass,
  play,
  register,
  signIn,
  skip,
  sleep,
  stubOf,
  until,
} from './helpers.ts';

beforeAll(migrate);

const fillRoom = async (code: string) => {
  const all: Client[] = [];
  for (let i = 0; i < ROOM.maxPlayers; i++) all.push(await Client.join(code));
  return all;
};

describe('開房與進房', () => {
  it('房號不重複，格式正確，查得到狀態', async () => {
    const codes = await Promise.all(Array.from({ length: 30 }, newRoom));
    expect(new Set(codes).size).toBe(30);
    for (const code of codes) expect(code).toMatch(/^[2-9A-HJKMNP-Z]{4}$/);
    const code = codes[0]!;
    expect((await api('GET', `/api/rooms/${code}`)).body).toEqual({
      exists: true,
      players: 0,
      phase: 'lobby',
    });
    await Client.join(code);
    expect((await api('GET', `/api/rooms/${code.toLowerCase()}`)).body.players).toBe(1);
    expect((await api('GET', '/api/rooms/ZZZZ')).body).toEqual({ exists: false, players: 0, phase: null });
    expect((await api('GET', '/api/rooms/bad')).status).toBe(400);
    expect((await api('GET', '/room/ABCD')).status).toBe(426);
  });

  it('同一個代碼只能被開一次', async () => {
    const code = await newRoom();
    expect(await stubOf(code).claim(code)).toBe(false);
  });

  it('welcome 之後收到完整快照；廣播裡沒有 ID、密鑰、別人的憑證', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('甲'));
    const b = await Client.join(code, newPlayer('乙'));
    await until(() => a.room?.seats.length === 2, '兩個座位');
    expect(a.me).toBe(0);
    expect(b.me).toBe(1);
    expect(a.room).toMatchObject({ code, phase: 'lobby', host: 0, crew: 2, unlocked: OPEN });
    expect(a.log.find((m) => m.t === 'snap')).toEqual({ t: 'snap', k: 0, f: 1, a: 0, d: {} });
    const seen = JSON.stringify(a.log);
    for (const secret of [a.player.id, a.player.key, b.player.id, b.player.key, b.seat]) {
      expect(seen).not.toContain(secret);
    }
  });

  it('不存在的房間說明原因；邀請連結則用同一個代碼重新打開', async () => {
    const lost = await Client.open('ZZZY');
    await until(() => lost.closed, 'closed');
    expect(lost.error).toBe('not-found');
    const invited = await Client.join('ZZZY', newPlayer(), undefined, '?open=1');
    expect(invited.room?.code).toBe('ZZZY');
    expect((await Client.join('ZZZY')).me).toBe(1);
    const odd = await Client.open('0000');
    await until(() => odd.error, 'err');
    expect(odd.error).toBe('not-found');
  });

  it('未送 join 的 ?open=1 握手不能開房，也不能寫入 DO 儲存或鬧鐘', async () => {
    const code = 'ZZZX';
    expect((await api('GET', `/api/rooms/${code}`)).body).toEqual({
      exists: false,
      players: 0,
      phase: null,
    });
    const probe = await Client.open(code, newPlayer(), '?open=1');
    await probe.close();
    expect((await api('GET', `/api/rooms/${code}`)).body.exists).toBe(false);
    const left = await inside(code, (_, state) => state.storage.list());
    expect(left.size).toBe(0);
    expect(await inside(code, (_, state) => state.storage.getAlarm())).toBeNull();
    expect(await inside(code, (room) => (room as unknown as { timer: unknown }).timer)).toBeNull();
    expect(await stubOf(code).claim(code)).toBe(true);
  });

  it('?open=1 連上卻不 join，逾時會斷線且不留下計時器', async () => {
    const code = 'ZZJT';
    const silent = await Client.open(code, newPlayer(), '?open=1');
    skip(SERVER.joinTimeoutMs + 1000);
    await inside(code, (room) => room.commit());
    await until(() => silent.closed, 'closed');
    expect(silent.closed).not.toBeNull();
    expect((await api('GET', `/api/rooms/${code}`)).body.exists).toBe(false);
    expect((await inside(code, (_, state) => state.storage.list())).size).toBe(0);
    expect(await inside(code, (_, state) => state.storage.getAlarm())).toBeNull();
    expect(await inside(code, (room) => (room as unknown as { timer: unknown }).timer)).toBeNull();
  });

  it('缺房 ?open=1 送垃圾訊息或 join 被拒，仍不寫入儲存', async () => {
    const junkCode = 'ZZJV';
    const junk = await Client.open(junkCode, newPlayer(), '?open=1');
    junk.ws.send('hello');
    await junk.close();
    expect((await api('GET', `/api/rooms/${junkCode}`)).body.exists).toBe(false);
    expect((await inside(junkCode, (_, state) => state.storage.list())).size).toBe(0);
    expect(await inside(junkCode, (_, state) => state.storage.getAlarm())).toBeNull();

    const deniedCode = 'ZZJD';
    const owner = await register();
    const fake = await Client.open(deniedCode, { ...newPlayer(), id: owner.id }, '?open=1');
    fake.hello();
    await until(() => fake.error, 'err');
    expect(fake.error).toBe('auth');
    expect((await api('GET', `/api/rooms/${deniedCode}`)).body.exists).toBe(false);
    expect((await inside(deniedCode, (_, state) => state.storage.list())).size).toBe(0);
    expect(await inside(deniedCode, (_, state) => state.storage.getAlarm())).toBeNull();
  });

  it('用 ?open=1 重開房間後，開房的人 ping 有回應', async () => {
    const host = await Client.join('ZZPK', newPlayer(), undefined, '?open=1');
    expect(host.room?.code).toBe('ZZPK');
    await host.ping();
    expect(host.closed).toBeNull();
  });

  it('過了 1-1 的人用 ?open=1 重開房間，welcome 看得到下一關', async () => {
    const p = await register();
    await env.DB.prepare(
      `INSERT INTO level_records VALUES (?1, ?2, ?3, ?4, 2, '[{"id":"secret-id","name":"小華"}]', ?5, 1, 1, ?6)`,
    )
      .bind(p.id, HOME[0]!, 1, 100, crypto.randomUUID(), 0)
      .run();
    const host = await Client.join('ZZPU', p, undefined, '?open=1');
    expect(host.room?.unlocked).toEqual([HOME[0], HOME[1]]);
  });

  it('重開時資料庫連不上，恢復後會補上進度', async () => {
    const p = await register();
    await env.DB.prepare(
      `INSERT INTO level_records VALUES (?1, ?2, ?3, ?4, 2, '[{"id":"secret-id","name":"小華"}]', ?5, 1, 1, ?6)`,
    )
      .bind(p.id, HOME[0]!, 1, 100, crypto.randomUUID(), 0)
      .run();
    const broken = {
      prepare: () => ({ bind: () => ({}) }),
      batch: () => Promise.reject(new Error('D1 down')),
    } as unknown as D1Database;
    const pending = await Client.open('ZZPD', p, '?open=1');
    await inside('ZZPD', (r) => Object.assign(r, { env: { ...env, DB: broken } }));
    pending.hello();
    await until(() => pending.me >= 0 || pending.error, 'welcome');
    expect(pending.error).toBeNull();
    const before = pending.room!.unlocked.length;
    await inside('ZZPD', (r) => Object.assign(r, { env }));
    await pending.ping();
    expect(pending.room!.unlocked).toHaveLength(before);
    await pass(20_000, [pending]);
    await until(() => pending.room!.unlocked.length > before, '補上進度');
    expect(pending.room?.unlocked).toEqual([HOME[0], HOME[1]]);
  });

  it('房間不存在時，?open=1 開房要走一般請求額度', async () => {
    const headers = { 'cf-connecting-ip': '203.0.113.41' };
    const me = newPlayer();
    let tries = 0;
    while ((await api('GET', '/api/me', { as: me, headers })).status !== 429) {
      if (++tries > 130) throw new Error('一般請求沒有上限');
    }
    const probe = await Client.open('ZZZW', me, '?open=1', headers);
    await until(() => probe.error, 'err');
    expect(probe.error).toBe('rate-limit');
    expect(
      (await api('GET', '/api/rooms/ZZZW', { headers: { 'cf-connecting-ip': '203.0.113.42' } })).body.exists,
    ).toBe(false);
  }, 20_000);

  it('房間已存在時，?open=1 進房不會多呼叫一次 status()', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('房主'));
    let statusCalls = 0;
    let original: (() => unknown) | undefined;
    await inside(code, (room) => {
      const proto = Object.getPrototypeOf(room) as { status: () => unknown };
      original = proto.status;
      proto.status = function (this: typeof room) {
        statusCalls++;
        return original!.call(this);
      };
    });
    try {
      const b = await Client.join(code, newPlayer('朋友'), undefined, '?open=1');
      expect(b.me).toBe(1);
      await until(() => a.room?.seats.length === 2, '房主看到朋友');
      expect(statusCalls).toBe(0);
    } finally {
      await inside(code, (room) => {
        if (original) (Object.getPrototypeOf(room) as { status: () => unknown }).status = original;
      });
    }
  });

  it('滿員時多的人進不來；離線夠久的位子可以讓出來', async () => {
    const code = await newRoom();
    const all = await fillRoom(code);
    const extra = await Client.join(code);
    await until(() => extra.closed, 'closed');
    expect(extra.error).toBe('full');
    await all[2]!.close();
    expect((await Client.join(code)).error).toBe('full');
    await pass(NET.seatStealMs, [all[0]!, all[1]!, all[3]!]);
    const friend = await Client.join(code, newPlayer('新朋友'));
    expect(friend.me).toBe(2);
    // 原本的人回來時位子已經給別人了
    const back = await Client.join(code, all[2]!.player, all[2]!.seat);
    expect(back.error).toBe('full');
  });

  it('版本不同、第一句不是 join、太久沒 join 都會斷線', async () => {
    const code = await newRoom();
    const old = await Client.open(code);
    old.hello(undefined, 999);
    await until(() => old.closed, 'closed');
    expect(old.error).toBe('version');

    const rude = await Client.open(code);
    rude.send({ t: 'start' });
    await until(() => rude.closed, 'closed');
    expect(rude.error).toBe('bad-message');

    const silent = await Client.open(code);
    const other = await Client.join(code);
    skip(10_000);
    await other.ping();
    await until(() => silent.closed, 'closed');
  });
});

describe('座位', () => {
  it('同一個 ID 回到原座位；舊分頁被取代', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    await b.close();
    await until(() => a.seatInfo(1)?.on === false, '乙離線');
    const back = await Client.join(code, b.player);
    expect(back.me).toBe(1);
    const second = await Client.join(code, b.player);
    expect(second.me).toBe(1);
    await until(() => back.closed, 'closed');
    expect(back.error).toBe('replaced');
    await a.ping();
    expect(a.seatInfo(1)?.on).toBe(true);
    expect(a.room?.seats).toHaveLength(2);
  });

  it('ID 不見了但有憑證：遊戲中、座位沒人連著才能接回，連著時搶不走', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    await play(code, [a, b]);
    const thief = await Client.join(code, newPlayer(), b.seat);
    expect(thief.me).toBe(2);
    expect(b.closed).toBeNull();
    // 切到背景（例如正在分享連結）也算連著
    b.send({ t: 'away', on: true });
    await b.ping();
    skip(NET.awayGraceMs);
    await a.ping();
    await until(() => a.seatInfo(1)?.on === false, '乙離線');
    expect((await Client.join(code, newPlayer(), b.seat)).me).toBe(3);

    await b.close();
    const reborn = await Client.join(code, newPlayer('同一支手機'), b.seat);
    expect(reborn.me).toBe(1);
    expect(reborn.seat).not.toBe(b.seat);
  });

  it('Messenger 清掉儲存空間後重開：新訪客已經登記了，還是坐回原位', async () => {
    const code = await newRoom();
    const all = [];
    for (let i = 0; i < 4; i++) all.push(await Client.join(code));
    await play(code, all);
    await all[3]!.close();
    // 網頁一打開就先登記新的訪客，比進房早
    const back = await Client.join(code, await register(), all[3]!.seat);
    expect({ me: back.me, error: back.error }).toEqual({ me: 3, error: null });
  }, 15_000);

  it('房主把網址列的連結貼給朋友：朋友坐自己的位子，房主回來還是房主', async () => {
    const known = await register();
    skip(2 * 60_000);
    const code = await newRoom();
    const host = await Client.join(code);
    await host.close(); // 切去貼連結，手機把網頁停掉了
    const friend = await Client.join(code, newPlayer(), host.seat);
    expect(friend.me).toBe(1);
    const back = await Client.join(code, host.player, host.seat);
    expect(back.me).toBe(0);
    await until(() => friend.room?.host === 0, '房主拿回來');

    // 玩到一半也一樣：早就有 ID 的玩家是另一個人，不是「同一支手機、資料被清掉」
    await play(code, [back, friend]);
    await back.close();
    const other = await Client.join(code, known, back.seat);
    expect(other.me).toBe(2);
  });

  it('玩到一半把網址列的連結貼給第一次玩的朋友：房主回來拿回座位，朋友自動換位子', async () => {
    const code = await newRoom();
    const host = await Client.join(code, await register());
    await play(code, [host]);
    await host.close();
    // 剛登記的新朋友和「同一支手機被清掉資料」分不出來，先讓他坐
    const friend = await Client.join(code, await register(), host.seat);
    expect(friend.me).toBe(0);
    const back = await Client.join(code, host.player, host.seat);
    expect(back.me).toBe(0);
    await until(() => friend.closed, '換位子');
    expect(friend.error).toBeNull(); // 沒有錯誤訊息，網頁會自己重連
    const again = await Client.join(code, friend.player, friend.seat);
    expect(again.me).toBe(1);
    await until(() => again.room?.host === 0, '房主還是房主');
    // 朋友的 ID 不能再用來要房主的座位
    expect(back.closed).toBeNull();
  }, 15_000);

  it('別人拿已註冊的 ID 但密鑰不對，進不來', async () => {
    const code = await newRoom();
    const p = await register();
    const fake = await Client.join(code, { ...newPlayer(), id: p.id });
    expect(fake.error).toBe('auth');
    await until(() => fake.closed, 'closed');
    expect(fake.closed).toBe(4401);
    // 沒註冊的 ID：座位上的人用的是另一把密鑰
    const guest = await Client.join(code);
    const copy = await Client.join(code, { ...newPlayer(), id: guest.player.id });
    expect(copy.error).toBe('auth');
    expect(guest.closed).toBeNull();
  });

  it('房主斷線時交給下一位，回來後拿回', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    const c = await Client.join(code);
    await a.close();
    await until(() => c.room?.host === 1, '乙是房主');
    b.send({ t: 'away', on: true });
    await b.ping();
    expect(c.room?.host).toBe(1); // 短暫切出去不算離開
    skip(NET.awayGraceMs);
    await c.ping();
    await until(() => c.room?.host === 2, '丙是房主');
    b.send({ t: 'away', on: false });
    await until(() => c.room?.host === 1, '乙回來');
    await Client.join(code, a.player, a.seat);
    await until(() => c.room?.host === 0, '甲回來');
  });

  it('踢人：只有房主可以，被踢的人進不來', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    b.send({ t: 'kick', seat: 0 });
    a.send({ t: 'kick', seat: 0 });
    await b.ping();
    expect(a.room?.seats).toHaveLength(2);
    a.send({ t: 'kick', seat: 1 });
    await until(() => b.closed, 'closed');
    expect(b.error).toBe('kicked');
    expect((await Client.join(code, b.player, b.seat)).error).toBe('kicked');
    expect(a.room?.seats).toHaveLength(1);
  });

  it('踢掉有登入 ID 的人：用登入前那個訪客身分也進不來', async () => {
    const code = await newRoom();
    const owner = await register();
    const id = (await signIn(owner, '阿寶踢')).body.id;
    const phone = await register();
    const signed = (await signIn(phone, '阿寶踢', true)).body as { id: string; key: string };
    expect(signed.id).toBe(id);
    const a = await Client.join(code);
    // 還沒換成新身分的分頁：自稱是舊的訪客，伺服器認得他是同一個人
    const b = await Client.join(code, phone);
    a.send({ t: 'kick', seat: b.me });
    await until(() => b.closed, 'closed');
    for (const again of [phone, { ...phone, ...signed }]) {
      expect((await Client.join(code, again)).error).toBe('kicked');
    }
  });

  it('只有房主能選關；沒暫停時非房主不能結束這一關（暫停時可以，見 pause-quit）', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    await inside(code, (room) => {
      room.data!.progress[a.player.id] = { stars: { [HOME[0]!]: 1 }, fails: {} };
    });
    b.send({ t: 'pick', level: HOME[1]! });
    await b.ping();
    await a.ping();
    expect(a.room?.level).toBe(HOME[0]);
    a.send({ t: 'pick', level: HOME[1]! });
    await until(() => b.room?.level === HOME[1], '房主選的');
    await play(code, [a, b]);
    b.send({ t: 'quit' });
    await b.ping();
    await a.ping();
    expect(a.room?.phase).toBe('playing');
  });

  it('解鎖這一關的人走了：退回還能玩的關，不會停在按了沒反應的關', async () => {
    for (const when of ['大廳', '玩到一半'] as const) {
      const code = await newRoom();
      const a = await Client.join(code);
      const b = await Client.join(code);
      await inside(code, (room) => {
        room.data!.progress[b.player.id] = { stars: { [HOME[0]!]: 1 }, fails: {} };
      });
      a.send({ t: 'pick', level: HOME[1]! });
      await until(() => b.room?.level === HOME[1], '選好');
      if (when === '玩到一半') {
        a.send({ t: 'start' });
        await a.phase('loading');
      }
      b.send({ t: 'leave' });
      await a.ping();
      if (when === '玩到一半') a.send({ t: 'quit' });
      await until(() => a.room?.phase === 'lobby' && a.room.seats.length === 1, when);
      expect(a.room, when).toMatchObject({ level: HOME[0], unlocked: [HOME[0]] });
      a.send({ t: 'start' });
      await a.phase('loading');
    }
  });

  it('主動離開：大廳空出位子，關卡中保留到回大廳', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    b.send({ t: 'leave' });
    await until(() => a.room?.seats.length === 1, '空出位子');
    const c = await Client.join(code);
    await play(code, [a, c]);
    c.send({ t: 'leave' });
    await until(() => a.seatInfo(1)?.on === false, '離線');
    expect(await gameOf(code)).toHaveProperty('c1');
    a.send({ t: 'quit' });
    await until(() => a.room?.phase === 'lobby' && a.room.seats.length === 1, '清掉座位');
  });

  it('改名、準備、表情（每秒一次）', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    b.send({ t: 'look', name: '阿寶', look: { who: 3 } });
    b.send({ t: 'ready', on: true });
    b.send({ t: 'emote', id: 2 });
    b.send({ t: 'emote', id: 3 });
    await b.ping();
    await a.ping();
    expect(a.seatInfo(1)).toMatchObject({ name: '阿寶', ready: true, look: { who: 3 } });
    expect(a.log.filter((m) => m.t === 'emote')).toEqual([{ t: 'emote', seat: 1, id: 2 }]);
  });
});

describe('大廳裡很安靜', () => {
  it('30 秒沒聲音的人仍在座位上，開始時算進人數；之後從換階段那一刻才開始算', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    skip(30_000);
    a.send({ t: 'start' });
    await a.phase('loading');
    expect(a.room).toMatchObject({ crew: 2, seats: [{ on: true }, { on: true }] });
    expect(await gameOf(code)).toHaveProperty('c1');
    skip(9000);
    await a.ping();
    expect(a.seatInfo(1)?.on).toBe(true);
    skip(1000);
    await a.ping();
    await until(() => a.seatInfo(1)?.on === false, '乙離線');
    b.send({ t: 'loaded' });
    await until(() => a.seatInfo(1)?.on, '有聲音就回來');
  });

  it('漏掉兩次慢心跳才算離線並關掉連線；連線真的斷掉時馬上顯示離線', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    const c = await Client.join(code);
    await c.close();
    await until(() => a.seatInfo(2)?.on === false, '丙馬上離線');
    skip(2 * NET.idlePingMs + 9000);
    await a.ping();
    expect(a.seatInfo(1)?.on).toBe(true);
    expect(b.closed).toBeNull();
    skip(1000);
    await a.ping();
    await until(() => a.seatInfo(1)?.on === false, '乙離線');
    await until(() => b.closed, 'closed');
  });

  it('遊戲中已經算離線的人，不會因為進到結算畫面就變回在線', async () => {
    const code = await newRoom();
    const [a, b] = [await Client.join(code), await Client.join(code)];
    await play(code, [a, b]);
    await pass(10_000, [a]);
    // 伺服器先回心跳、再廣播誰離線，忙碌的電腦上會晚一點才到
    await until(() => a.seatInfo(1)?.on === false, '乙離線');
    await finish(code, [a], 0);
    await a.ping();
    expect(a.seatInfo(1)?.on).toBe(false);
    await evictDurableObject(stubOf(code));
    await a.ping();
    expect(a.seatInfo(1)?.on).toBe(false);
    await b.ping();
    await until(() => a.seatInfo(1)?.on, '有聲音就回來');
  });
});

describe('壞訊息與洪水', () => {
  it('看不懂的訊息先警告，累積太多就斷線', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    a.ws.send('hello');
    await until(() => a.error, 'err');
    expect(a.error).toBe('bad-message');
    expect(a.closed).toBeNull();
    a.ws.send(new Uint8Array(10));
    for (const raw of ['{}', '[]', `{"t":"start","x":"${'x'.repeat(3000)}"}`]) a.ws.send(raw);
    await until(() => a.closed, 'closed');
    expect((await Client.join(code)).room?.phase).toBe('lobby');
  });

  it('巨大的訊息馬上斷線', async () => {
    const a = await Client.join(await newRoom());
    a.ws.send('x'.repeat(100_000));
    await until(() => a.closed, 'closed');
    expect(a.error).toBe('bad-message');
  });

  it('送太快會丟掉並警告；一直不停就斷線；別人不受影響', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    for (let i = 0; i < 100; i++) a.send({ t: 'ping', c: i, k: 0 });
    await until(() => a.error === 'rate-limit', 'rate-limit');
    await sleep(50);
    const pongs = a.log.filter((m) => m.t === 'pong').length;
    expect(pongs).toBeGreaterThanOrEqual(50);
    expect(pongs).toBeLessThan(80);
    expect(a.closed).toBeNull();
    for (let i = 0; i < 400; i++) a.send({ t: 'ping', c: i, k: 0 });
    await until(() => a.closed, 'closed');
    await b.ping();
    expect(b.seatInfo(0)?.on).toBe(false);
  });
});

describe('休眠與關閉', () => {
  it('大廳休眠後連線還在，座位與房主不變', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('甲'));
    const b = await Client.join(code, newPlayer('乙'));
    await evictDurableObject(stubOf(code));
    await b.ping();
    b.send({ t: 'ready', on: true });
    await until(() => a.seatInfo(1)?.ready, '醒來後照常廣播');
    expect(a.room).toMatchObject({
      host: 0,
      seats: [
        { name: '甲', on: true },
        { name: '乙', on: true },
      ],
    });
    await a.ping();
  });

  it('房主沒了聲音：房間每次都休眠過，還是會發現並換人', async () => {
    const code = await newRoom();
    const [a, b] = [await Client.join(code), await Client.join(code)];
    // 手機沒電或進了隧道：連線沒有正常關閉。朋友照大廳的節奏每 20 秒一次心跳
    for (let i = 0; i < 4; i++) {
      skip(NET.idlePingMs);
      await evictDurableObject(stubOf(code));
      await b.ping();
    }
    expect(b.seatInfo(a.me)?.on).toBe(false);
    expect(b.room?.host).toBe(b.me);
    b.send({ t: 'start' });
    await b.phase('loading');
  });

  it('切到背景的時間，休眠後照算', async () => {
    const code = await newRoom();
    const [a, b] = [await Client.join(code), await Client.join(code)];
    a.send({ t: 'away', on: true });
    await a.ping();
    await evictDurableObject(stubOf(code));
    skip(NET.awayGraceMs);
    await b.ping();
    await until(() => b.seatInfo(0)?.on === false, '甲離線');
    expect(a.closed).toBeNull(); // 背景的連線留著，回來就能接著用
  });

  it('大廳沒有計時器在跑，才能休眠', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    await a.ping();
    const timer = await inside(code, (room) => (room as unknown as { timer: unknown }).timer);
    expect(timer).toBeNull();
  });

  it('沒人連線滿十分鐘才關閉，關閉後代碼可以重用', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    expect(await runDurableObjectAlarm(stubOf(code))).toBe(true);
    await a.close();
    skip(NET.roomIdleMs - 5000);
    await runDurableObjectAlarm(stubOf(code));
    expect((await api('GET', `/api/rooms/${code}`)).body.exists).toBe(true);
    skip(5000);
    expect(await runDurableObjectAlarm(stubOf(code))).toBe(true);
    expect((await api('GET', `/api/rooms/${code}`)).body.exists).toBe(false);
    const left = await inside(code, (_, state) => state.storage.list());
    expect(left.size).toBe(0);
    expect(await stubOf(code).claim(code)).toBe(true);
  });
});
