import { describe, expect, it } from 'vitest';
import { PAYER, Queue, standsOf } from '../../../src/client/play/model/queue.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { RULES } from '../../../src/shared/sim/rules.ts';

const map = parseLevel(levelById('2-6')!);
const windows = map.stations.filter((s) => s.kind === 'serve');
const open = () => false;
const atWindow = (s?: { x: number; y: number; window: { x: number; y: number } }) =>
  s !== undefined && s.x === s.window.x && s.y === s.window.y;

describe('櫃檯客人排隊', () => {
  it('先來的先站空的窗口，窗口不夠就站在旁邊', () => {
    const orders = ['o1', 'o2', 'o3', 'o4', 'o5'];
    const at = new Queue(map).update(orders, open);
    expect(orders.map((o) => atWindow(at.get(o)))).toEqual([true, true, true, true, false]);
    expect(new Set([...at.values()].map((s) => `${s.x},${s.y}`)).size).toBe(5);
  });

  it('站好就不換；有窗口空出來，等著的人遞補', () => {
    const queue = new Queue(map);
    const first = new Map(queue.update(['o1', 'o2', 'o3', 'o4', 'o5'], open));
    const next = queue.update(['o1', 'o3', 'o4', 'o5'], open);
    for (const o of ['o1', 'o3', 'o4']) expect(next.get(o)).toBe(first.get(o));
    expect(next.get('o5')).toBe(first.get('o2'));
  });

  it('不站在沒開的窗口，窗口關了就換地方', () => {
    const queue = new Queue(map);
    const before = queue.update(['o1', 'o2', 'o3'], (s) => s.x > 5);
    expect([...before.values()].every((s) => s.window.x < 5)).toBe(true);
    const after = queue.update(['o1', 'o2', 'o3'], (s) => s.x < 5);
    expect([...after.values()].every((s) => s.window.x > 5)).toBe(true);
  });

  it('叫人結帳的客人站在他的窗口，別人讓開', () => {
    const queue = new Queue(map);
    const id = windows[0]!.id;
    expect(queue.update(['o1'], open).get('o1')!.window.id).toBe(id);
    const at = queue.update(['o1'], open, id);
    expect(at.get(PAYER)!.window.id).toBe(id);
    expect(atWindow(at.get('o1'))).toBe(true);
    expect(at.get('o1')).not.toBe(at.get(PAYER));
    expect(queue.update(['o1'], open).has(PAYER)).toBe(false);
  });

  it('每個櫃檯關都站得下最多的單，再加一位結帳的', () => {
    for (const level of LEVELS.filter((l) => l.service === 'counter'))
      expect(standsOf(parseLevel(level)).length, level.id).toBeGreaterThan(RULES.limit(4));
  });
});
