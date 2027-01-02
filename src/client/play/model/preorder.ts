import type { Json } from '../../../shared/entities.ts';
import type { BellWire, ChefWire } from '../../../shared/sim/types.ts';

/** 學生預訂單的一樣餐（問題 104）：要幾份、還差幾份 */
export interface PreorderItem {
  id: string;
  want: number;
  short: number;
}

/**
 * 公布後到學生走進來看公布的那一波，倒數中看這一波還沒拿到的人。
 * 備餐檯、攤位架和正端在手上的備餐都算已經做好。
 */
export function preorderOf(entities: ReadonlyMap<string, Json>, b: BellWire): PreorderItem[] {
  const want = new Map<string, number>();
  const asked = b.active ? b.students.filter((s) => s.wave === b.wave).map((s) => s.r) : (b.order ?? []);
  for (const r of asked) want.set(r, (want.get(r) ?? 0) + 1);
  const ready = [...b.prep, ...b.stall];
  for (const [key, value] of entities) {
    const held = /^c\d+$/.test(key) ? (value as unknown as ChefWire).h : undefined;
    if (held?.t === 'bundle') ready.push(...held.r);
  }
  // 照固定順序排，數字變了位置也不跳
  return [...want]
    .sort(([a], [c]) => a.localeCompare(c))
    .map(([id, n]) => ({ id, want: n, short: Math.max(0, n - ready.filter((r) => r === id).length) }));
}
