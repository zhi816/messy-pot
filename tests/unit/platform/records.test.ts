import { describe, expect, it } from 'vitest';
import type { LevelRecord } from '../../../src/client/contract.ts';
import { mergeRecords, parseRecords } from '../../../src/client/platform/records.ts';

const raw = (patch: Record<string, unknown> = {}): Record<string, unknown> => ({
  level: '1-1',
  stars: 2,
  score: 120,
  crew: 2,
  mates: ['小宇'],
  ...patch,
});

const without = (key: string): Record<string, unknown> => {
  const row = raw();
  delete row[key];
  return row;
};

const record = (
  level: string,
  stars: number,
  score: number,
  patch: Partial<LevelRecord> = {},
): LevelRecord => ({
  level,
  stars,
  score,
  crew: 2,
  mates: ['小宇'],
  ...patch,
});

const byLevel = (...rows: LevelRecord[]): Map<string, LevelRecord> =>
  new Map(rows.map((row) => [row.level, row]));

describe('parseRecords 讀取', () => {
  it('不是陣列、null、空陣列都回空陣列', () => {
    for (const input of [null, undefined, {}, { 0: raw() }, '1-1', 42, true, () => {}]) {
      expect(parseRecords(input)).toEqual([]);
    }
    expect(parseRecords([])).toEqual([]);
  });

  it('合法列保留全部欄位；0 星 / 0 分 / 0 人也不算壞資料', () => {
    const rows = [
      raw(),
      raw({ level: '4-6', stars: 0, score: 0, crew: 0, mates: ['小宇', '阿明'] }),
      raw({ level: '1-6', stars: 3, score: 345, crew: 4, mates: [] }),
    ];
    expect(parseRecords(rows)).toEqual(rows);
  });

  it('略過非物件列，以及其他合法列中的壞列', () => {
    const goodA = raw();
    const goodB = raw({ level: '4-6', stars: 3, score: 300, crew: 4 });
    const input = [
      null,
      undefined,
      0,
      42,
      '1-1',
      true,
      [],
      goodA,
      raw({ level: undefined }),
      raw({ level: 3 }),
      raw({ stars: undefined }),
      raw({ score: undefined }),
      without('level'),
      without('stars'),
      without('score'),
      goodB,
    ];
    expect(parseRecords(input)).toEqual([goodA, goodB]);
  });

  it('缺 crew 回退 1；缺 mates 回退空陣列', () => {
    expect(parseRecords([without('crew')])).toEqual([raw({ crew: 1 })]);
    expect(parseRecords([without('mates')])).toEqual([raw({ mates: [] })]);
    expect(parseRecords([raw({ crew: null, mates: null })])).toEqual([raw({ crew: 1, mates: [] })]);
  });

  it('負數：星星或分數負數整列略過；crew 負數回退 1', () => {
    expect(parseRecords([raw({ stars: -1 }), raw({ score: -1 })])).toEqual([]);
    expect(parseRecords([raw({ stars: 0, score: 0, crew: -2 })])).toEqual([
      raw({ stars: 0, score: 0, crew: 1 }),
    ]);
  });

  it('NaN／非有限數字：星星或分數壞整列略過；crew 壞了回退 1', () => {
    const badStars = [Number.NaN, Number.POSITIVE_INFINITY, Number.NEGATIVE_INFINITY].flatMap((stars) =>
      parseRecords([raw({ stars })]),
    );
    const badScores = [Number.NaN, Number.POSITIVE_INFINITY, Number.NEGATIVE_INFINITY].flatMap((score) =>
      parseRecords([raw({ score })]),
    );
    expect(badStars).toEqual([]);
    expect(badScores).toEqual([]);
    expect(parseRecords([raw({ crew: Number.NaN }), raw({ crew: Number.POSITIVE_INFINITY })])).toEqual([
      raw({ crew: 1 }),
      raw({ crew: 1 }),
    ]);
  });

  it('字串當數字：星星或分數是字串整列略過；crew 是字串回退 1', () => {
    expect(
      parseRecords([raw({ stars: '3' }), raw({ score: '120' }), raw({ stars: '0', score: '0' })]),
    ).toEqual([]);
    expect(parseRecords([raw({ crew: '2' })])).toEqual([raw({ crew: 1 })]);
  });

  it('mates 混了別的東西：只留字串；不是陣列回退空陣列', () => {
    const mixed = raw({
      level: '4-3',
      mates: ['小宇', 3, null, { name: '阿明' }, ['阿明'], true, '', '阿明'],
    });
    expect(parseRecords([mixed])).toEqual([raw({ level: '4-3', mates: ['小宇', '', '阿明'] })]);
    for (const mates of ['小宇', null, 7, { 0: '小宇' }, undefined]) {
      expect(parseRecords([raw({ mates })])).toEqual([raw({ mates: [] })]);
    }
  });
});

describe('mergeRecords 合併', () => {
  it('空的舊 Map 會加入新紀錄；不修改舊 Map', () => {
    const old = new Map<string, LevelRecord>();
    const added = record('1-1', 1, 50);
    const next = mergeRecords(old, [added]);
    expect(next).not.toBe(old);
    expect(next.get('1-1')).toEqual(added);
    expect(old.size).toBe(0);
  });

  it('沒有變化（空陣列／一樣好／變差）時回傳同一個 Map', () => {
    const old = byLevel(record('1-1', 2, 120), record('4-6', 3, 300));
    expect(mergeRecords(old, [])).toBe(old);
    expect(mergeRecords(old, [record('1-1', 2, 120)])).toBe(old);
    expect(mergeRecords(old, [record('1-1', 2, 120, { crew: 4, mates: ['阿明'] })])).toBe(old);
    expect(mergeRecords(old, [record('1-1', 1, 999), record('4-6', 3, 299)])).toBe(old);
  });

  it('先比星數再比分數：星數多優先，同星數才比分數', () => {
    const old = byLevel(record('1-1', 1, 500), record('1-2', 2, 100), record('1-3', 2, 100));
    const next = mergeRecords(old, [record('1-1', 2, 50), record('1-2', 2, 99), record('1-3', 2, 101)]);
    expect(next.get('1-1')).toEqual(record('1-1', 2, 50));
    expect(next.get('1-2')).toEqual(record('1-2', 2, 100));
    expect(next.get('1-3')).toEqual(record('1-3', 2, 101));
  });

  it('一樣好保留舊的（即使 crew／mates 不同），不換 Map', () => {
    const old = byLevel(record('1-1', 2, 120, { crew: 2, mates: ['小宇'] }));
    const next = mergeRecords(old, [record('1-1', 2, 120, { crew: 4, mates: ['阿明'] })]);
    expect(next).toBe(old);
    expect(next.get('1-1')).toEqual(record('1-1', 2, 120, { crew: 2, mates: ['小宇'] }));
  });

  it('星數或分數變差不能蓋掉較好的舊紀錄', () => {
    const old = byLevel(record('1-1', 3, 200), record('1-2', 2, 100));
    const next = mergeRecords(old, [record('1-1', 2, 999), record('1-2', 2, 99)]);
    expect(next).toBe(old);
    expect(next.get('1-1')).toEqual(record('1-1', 3, 200));
    expect(next.get('1-2')).toEqual(record('1-2', 2, 100));
  });

  it('同一批裡同一關出現兩次：保留最好的；一樣好留先出現的', () => {
    const a = record('1-1', 2, 100, { mates: ['A'] });
    const worse = record('1-1', 2, 80, { mates: ['B'] });
    const better = record('1-1', 3, 10, { mates: ['C'] });
    const same = record('1-1', 2, 100, { mates: ['D'] });
    expect(mergeRecords(new Map(), [a, worse]).get('1-1')).toEqual(a);
    expect(mergeRecords(new Map(), [worse, a]).get('1-1')).toEqual(a);
    expect(mergeRecords(new Map(), [a, same]).get('1-1')).toEqual(a);
    expect(mergeRecords(new Map(), [a, better]).get('1-1')).toEqual(better);
  });

  it('同一批先差後好會更新；更新後不會被後面較差或一樣好的蓋回去', () => {
    const old = byLevel(record('1-1', 2, 100));
    const worse = record('1-1', 2, 90);
    const better = record('1-1', 3, 10);
    const laterWorse = record('1-1', 3, 5);
    const laterSame = record('1-1', 3, 10, { mates: ['阿明'] });
    const next = mergeRecords(old, [worse, better, laterWorse, laterSame]);
    expect(next).not.toBe(old);
    expect(next.get('1-1')).toEqual(better);
  });

  it('不同關卡各自合併；有變化才回傳新 Map，也只有較好的列被替換', () => {
    const old = byLevel(record('1-1', 2, 100), record('1-2', 2, 100), record('1-3', 3, 300));
    const next = mergeRecords(old, [record('1-1', 3, 150), record('1-2', 2, 90), record('1-4', 1, 20)]);
    expect(next).not.toBe(old);
    expect(next.size).toBe(4);
    expect(next.get('1-1')).toEqual(record('1-1', 3, 150));
    expect(next.get('1-2')).toBe(old.get('1-2'));
    expect(next.get('1-3')).toBe(old.get('1-3'));
    expect(next.get('1-4')).toEqual(record('1-4', 1, 20));
    expect(old.size).toBe(3);
  });
});
