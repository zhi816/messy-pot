/**
 * 客人進場時間表（草案，還沒放進遊戲）。
 * prep：開工後的備料秒數，不算進關卡時間。
 * first：前半場每位客人坐下的秒數（0 = 備料結束、時間開始走）。
 * waves：後半場一波一波，每一波是幾位客人各自坐下的秒數。
 */
export interface Schedule {
  prep: number;
  first: readonly number[];
  waves: readonly (readonly number[])[];
}

export const SCHEDULES: Readonly<Record<string, Readonly<Record<number, Schedule>>>> = {
  '4-1': {
    1: { prep: 20, first: [0, 65], waves: [[120]] },
    2: { prep: 20, first: [0, 2, 48], waves: [[95, 97], [132]] },
    3: { prep: 20, first: [0, 2, 42], waves: [[90, 92], [130, 132]] },
    4: { prep: 20, first: [0, 2, 4, 40], waves: [[84, 86, 88], [130, 132]] },
  },
  '4-2': {
    1: { prep: 25, first: [0], waves: [[75]] },
    2: { prep: 25, first: [0, 2, 45], waves: [[90, 92], [130]] },
    3: { prep: 25, first: [0, 2, 32, 58], waves: [[90, 92], [128, 130]] },
    4: { prep: 25, first: [0, 2, 4, 40], waves: [[80, 82, 84], [126, 128, 130]] },
  },
  '4-3': {
    1: { prep: 30, first: [0, 48, 96], waves: [[145], [188]] },
    2: { prep: 30, first: [0, 2, 32, 62, 92], waves: [[126, 128], [160, 162], [192]] },
    3: { prep: 30, first: [0, 2, 22, 46, 70, 94], waves: [[122, 124, 126], [156, 158], [190, 192]] },
    4: { prep: 30, first: [0, 2, 4, 22, 42, 62, 82, 100], waves: [[120, 122, 124], [154, 156, 158], [190, 192]] },
  },
};

export const arrivalsOf = (s: Schedule): number[] => [...s.first, ...s.waves.flat()];
