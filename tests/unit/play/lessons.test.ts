import { describe, expect, it } from 'vitest';
import { COACH, coachParts, coachSlot } from '../../../src/client/play/model/coach.ts';
import { howTo } from '../../../src/client/play/model/hud.ts';
import { LESSONS, type LessonKey, learnedFrom, lessonStep } from '../../../src/client/play/model/lessons.ts';
import { Q } from '../../../src/shared/config.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { Terrain } from '../../../src/shared/levels/terrain.ts';
import type { LevelDef } from '../../../src/shared/levels/types.ts';
import { recipeOf } from '../../../src/shared/recipes.ts';
import { play } from '../../helpers/play.ts';

/** 每種新玩法在第一次出現的那一關要有教學，照實際做到哪一步講（問題 83） */
const IDS = ['1-1', '1-2', '1-3', '1-4', '1-5', '1-6', '2-1', '2-2', '2-3', '2-4', '2-5', '2-6'];
const HAS: Readonly<Record<LessonKey, (level: LevelDef) => boolean>> = {
  restock: (l) => parseLevel(l).stations.some((s) => s.kind === 'supply'),
  table: (l) => l.service === 'table',
  dishes: (l) => parseLevel(l).stations.some((s) => s.kind === 'sink'),
  seat: (l) => l.seating?.mode === 'player',
  dumbwaiter: (l) => parseLevel(l).stations.some((s) => s.kind === 'dumbwaiter'),
  feast: (l) => !!l.feast,
  window: (l) => (l.flow?.window ?? 0) > 0,
  assemble: (l) => l.cycle.flat().includes('rice-ball'),
  curb: (l) => (l.flow?.curb ?? 0) > 0,
  bell: (l) => !!l.bell,
};

/** 讓兩個機器人玩完一整關：每一步出現過哪些提示、真的事件讓哪些項目算學會 */
function round(id: string) {
  const level = levelById(id)!;
  const said = new Map<string, LessonKey>();
  const { game, events } = play(level, 2, {
    inspect: (g) => {
      const entities = new Map<string, Json>(Object.entries(g.entities()));
      for (const me of [0, 1]) {
        const step = lessonStep({
          entities,
          level,
          map: g.map,
          me,
          learned: new Set(),
        });
        if (step) said.set(step.text, step.key);
        // 同一關排後面的項目：前面的學會了才輪得到
        const rest = lessonStep({
          entities,
          level,
          map: g.map,
          me,
          learned: new Set(LESSONS[id]!.slice(0, 1)),
        });
        if (rest) said.set(rest.text, rest.key);
      }
    },
  });
  const learned = new Set<LessonKey>();
  for (const e of events)
    for (const me of [0, 1]) {
      const key = learnedFrom(e, e.id ? game.map.byId.get(e.id) : undefined, me, level);
      if (key) learned.add(key);
    }
  return { said, learned };
}

/** 照畫面上那個框實際換行：每一段要塞得進一行，行數要裝得下 */
function fits(level: LevelDef, text: string): void {
  for (const [w, h] of [
    [667, 325],
    [844, 390],
  ] as const) {
    const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
    const slot = coachSlot(level, w, h, u, { top: 0, right: 0, bottom: 0, left: 0 });
    const perLine = Math.floor((slot.w - 10 * u) / (COACH.font * u));
    const tag = `${level.id} ${w}「${text}」框 ${Math.round(slot.w)}×${Math.round(slot.h)}`;
    let lines = 0;
    for (const clause of coachParts(text)) {
      let used = 0;
      lines++;
      for (const part of clause) {
        // 全形逗號貼在行尾可以超出半個字
        const size = [...part].length - (part.endsWith('，') ? 0.5 : 0);
        expect(size, `${tag}：「${part}」一行放不下`).toBeLessThanOrEqual(perLine + 0.5);
        if (used + size > perLine + 0.5) {
          lines++;
          used = 0;
        }
        used += size;
      }
    }
    // 一行放得下整句就不會在逗號換行
    if ([...text].length <= perLine) lines = 1;
    expect(lines * 16 * u + 6 * u, `${tag}：要 ${lines} 行`).toBeLessThanOrEqual(slot.h + 1);
  }
}

describe('新玩法教學（問題 83）', () => {
  it('每一項都教在第一次出現的那一關', () => {
    for (const key of Object.keys(HAS) as LessonKey[]) {
      const first = IDS.find((id) => HAS[key](levelById(id)!))!;
      expect(LESSONS[first], `${key} 第一次出現在 ${first}`).toContain(key);
      expect(
        IDS.filter((id) => LESSONS[id]?.includes(key)),
        `${key} 只教一次`,
      ).toEqual([first]);
    }
  });

  it.each(Object.keys(LESSONS))(
    '%s：實際玩一局，每一項提示都出現，做過的事件算學會',
    (id) => {
      const { said, learned } = round(id);
      for (const key of LESSONS[id]!) {
        expect([...said.values()], `${key} 沒出現過`).toContain(key);
        expect([...learned], `${key} 做過了卻沒記成學會`).toContain(key);
      }
      for (const text of said.keys()) fits(levelById(id)!, text);
    },
    120_000,
  );

  it('學會了就不再講', () => {
    const level = levelById('1-2')!;
    const map = parseLevel(level);
    const entities = new Map<string, Json>([
      ['c0', { x: 0, y: 0, f: 0 }],
      ['g', { served: 0 } as Json],
    ]);
    for (const s of map.stations) if (s.kind === 'supply') entities.set(s.id, { pair: s.stock!.pairIdx });
    const scene = { entities, level, map, me: 0 };
    expect(lessonStep({ ...scene, learned: new Set() })?.text).toBe('賣完時，來搬箱子補貨');
    // 問題 98：還不用補時不框箱子
    expect(lessonStep({ ...scene, learned: new Set() })?.marks).toEqual([]);
    expect(lessonStep({ ...scene, learned: new Set<LessonKey>(['restock']) })).toBeNull();
  });

  it('送菜梯：要這道菜的客人在另一層才提示', () => {
    const level = levelById('1-5')!;
    const { map } = new Terrain(level);
    const [first, second] = level.screens!;
    const inside = ([x, y, w, h]: readonly [number, number, number, number], s: { x: number; y: number }) =>
      s.x >= x && s.x < x + w && s.y >= y && s.y < y + h;
    const chairOn = (screen: typeof first) =>
      map.stations.find((s) => s.table !== undefined && s.kind !== 'box' && inside(screen!, s))!;
    const [here, there] = [chairOn(first), chairOn(second)];
    const dish = level.cycle.flat().find((id) => recipeOf(id).parts.length === 1)!;
    const held = { t: 'food', p: recipeOf(dish).parts[0]! };
    const said = (at: readonly string[], ask = false) => {
      const entities = new Map<string, Json>([
        ['c0', { x: here.x * Q, y: here.y * Q, h: held }],
        ['g', { served: 0 }],
        ...at.map((id, i): [string, Json] => [`o${i}`, { at: id, r: [dish], ...(ask ? { ask: 1 } : {}) }]),
      ]);
      return lessonStep({ entities, level, map, me: 0, learned: new Set<LessonKey>() })?.text;
    };
    expect(said([there.id])).toBe('放上送菜梯');
    expect(said([here.id]), '同一層的客人直接端過去').toBeUndefined();
    expect(said([there.id, here.id]), '同一層也有人要').toBeUndefined();
    expect(said([]), '沒有人要這道菜').toBeUndefined();
    expect(said([there.id], true), '還沒點餐').toBeUndefined();
  });

  it('第一次補貨的那一關，今日菜單先講', () => {
    expect(howTo(levelById('1-2')!).join('')).toContain('搬箱補貨');
    expect(howTo(levelById('1-1')!).join('')).not.toContain('補貨');
  });
});
