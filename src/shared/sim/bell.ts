import type { BellDef } from '../levels/types.ts';

/** 一波學生各要什麼。提早抽好，才能公布給玩家先備餐（問題 104） */
export function drawWave(bell: BellDef, crew: number, random: () => number): string[] {
  const n = bell.wave[Math.min(Math.max(crew, 1), bell.wave.length) - 1] ?? bell.wave[0]!;
  return Array.from({ length: n }, () => bell.stallItems[Math.floor(random() * bell.stallItems.length)]!);
}
