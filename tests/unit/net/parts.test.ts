import { describe, expect, it } from 'vitest';
import { CommandLog } from '../../../src/client/net/commands.ts';
import { EventGate } from '../../../src/client/net/events.ts';
import { IntentLog } from '../../../src/client/net/intents.ts';
import { roomUrl } from '../../../src/client/net/origin.ts';
import { createSeatStore, roomFromPath } from '../../../src/client/net/seat-store.ts';

describe('IntentLog', () => {
  it('重新載入網頁後，從伺服器處理過的序號接著編', () => {
    const log = new IntentLog();
    expect(log.ready).toBe(false);
    log.ack(57);
    expect(log.ready).toBe(true);
    expect(log.number({ t: 'mv', c: 1 }, 10, 0)).toEqual({ t: 'mv', c: 1, s: 58, k: 10 });
    log.ack(12); // 伺服器換了新座位，序號變小也沒關係
    expect(log.number({ t: 'drop' }, 11, 0).s).toBe(59);
  });

  it('排隊時新的改道蓋掉舊的', () => {
    const log = new IntentLog();
    log.hold({ t: 'ac', on: true });
    log.hold({ t: 'mv', c: 1 });
    log.hold({ t: 'it', id: 's3' });
    log.hold({ t: 'mv', c: 2 });
    log.hold({ t: 'ac', on: true });
    log.hold({ t: 'ac', on: false });
    expect(log.redirected).toBe(true);
    expect(log.release()).toEqual([
      { t: 'mv', c: 2 },
      { t: 'ac', on: false },
    ]);
    expect(log.release()).toEqual([]);
  });

  it('補送保留原本的 s 與 k、順序不變，只送一次，被蓋掉的改道不送', () => {
    const log = new IntentLog();
    log.ack(0);
    log.revive(0);
    log.number({ t: 'mv', c: 1 }, 10, 0);
    log.number({ t: 'mv', c: 2 }, 12, 0);
    log.number({ t: 'ac', on: true }, 14, 0);
    log.number({ t: 'it', id: 's3' }, 16, 0);
    expect(log.steering).toBe(true);
    log.lost();
    expect(log.ready).toBe(false);
    log.ack(1);
    expect(log.steering).toBe(false); // 還沒補送，伺服器說的位置就是對的
    expect(log.revive(100)).toEqual([
      { t: 'ac', on: true, s: 3, k: 14 },
      { t: 'it', id: 's3', s: 4, k: 16 },
    ]);
    expect(log.revive(100)).toEqual([]);
    log.ack(4);
    expect(log.steering).toBe(false);
    expect(log.oldestSentAt).toBeNull();
  });
});

describe('CommandLog', () => {
  it('之後的心跳有回應才算送達；太久的作廢', () => {
    const log = new CommandLog();
    log.add({ t: 'ready', on: true }, 100, true);
    log.add({ t: 'pick', level: 'a' }, 200, true);
    log.add({ t: 'ready', on: false }, 300, true);
    log.add({ t: 'start' }, 90, false); // 斷線時按的，還沒送出去
    log.confirm(250);
    expect(log.resend(1000)).toEqual([{ t: 'ready', on: false }, { t: 'start' }]);
    log.confirm(1001);
    expect(log.resend(1100)).toEqual([]);
    log.add({ t: 'again' }, 1200, false);
    expect(log.resend(20_000)).toEqual([]);
  });
});

describe('EventGate', () => {
  const at = (k: number, e: string, id = 's1') => ({ k, e, id });
  it('太舊的裝飾略過，影響結果的一定送到', () => {
    const gate = new EventGate();
    const got = gate.pass([at(60, 'take'), at(60, 'serve'), at(61, 'end'), at(75, 'put')], 100);
    expect(got.map((e) => e.e)).toEqual(['serve', 'end', 'put']);
  });
  it('重連時重複送來的只算一次；同一批裡長得一樣的都算', () => {
    const gate = new EventGate();
    const miss = { k: 10, e: 'miss', x: { r: 'soup', pay: -10 } };
    expect(gate.pass([miss, { ...miss }], 10)).toHaveLength(2);
    expect(gate.pass([miss, at(12, 'put')], 12)).toEqual([at(12, 'put')]);
  });
});

describe('座位憑證', () => {
  function setup(at: string, broken = false) {
    let href = at;
    let writes = 0;
    const saved = new Map<string, string>();
    const parts = {
      storage: () => {
        if (broken) throw new Error('SecurityError');
        return {
          getItem: (k: string) => saved.get(k) ?? null,
          setItem: (k: string, v: string) => void saved.set(k, v),
          removeItem: (k: string) => void saved.delete(k),
        };
      },
      location: () => new URL(href),
      replaceUrl: (url: string) => {
        writes++;
        href = new URL(url, href).href;
      },
    };
    return {
      seats: createSeatStore(parts),
      reopen: () => createSeatStore(parts),
      saved,
      href: () => href,
      writes: () => writes,
    };
  }

  it('放在 # 後面，保留其他參數；沒變就不重寫網址', () => {
    const t = setup('https://pot.test/r/ab2c?net=bad');
    t.seats.set('AB2C', 'to/k en');
    expect(t.href()).toBe('https://pot.test/r/AB2C?net=bad#s=to%2Fk%20en');
    t.seats.set('AB2C', 'to/k en');
    expect(t.writes()).toBe(1);
    expect(t.reopen().get('AB2C')).toBe('to/k en');
  });

  it('儲存空間不能用時靠網址接回；別的房間的憑證不拿來用', () => {
    const t = setup('https://pot.test/', true);
    t.seats.set('AB2C', 'token');
    expect(t.href()).toBe('https://pot.test/r/AB2C#s=token');
    expect(t.reopen().get('AB2C')).toBe('token');
    expect(t.reopen().get('XY34')).toBeNull();
  });

  it('離開後兩個地方都清掉', () => {
    const t = setup('https://pot.test/r/AB2C');
    t.seats.set('AB2C', 'token');
    t.seats.clear('AB2C');
    expect(t.href()).toBe('https://pot.test/r/AB2C');
    expect(t.saved.size).toBe(0);
    expect(t.reopen().get('AB2C')).toBeNull();
  });

  it('壞掉的網址不當掉', () => {
    expect(setup('https://pot.test/r/AB2C#s=%E0%A4%A').seats.get('AB2C')).toBeNull();
    expect(roomFromPath('/r/%E0%A4%A')).toBeNull();
  });
});

describe('roomUrl', () => {
  it('http 換成 ws；要重開房間時帶 open=1', () => {
    expect(roomUrl('https://a.b', 'AB2C', true)).toBe('wss://a.b/room/AB2C?open=1');
    expect(roomUrl('http://localhost:5173', 'AB2C', false)).toBe('ws://localhost:5173/room/AB2C');
  });
});
