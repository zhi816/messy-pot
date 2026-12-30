import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';

const ROOT = path.resolve(import.meta.dirname, '../..');
const DATA = path.join(ROOT, 'docs/levels/data');
const TOOLS = path.join(ROOT, 'docs/levels/tools');

interface AuditWarning {
  code: 'no-sink-counter' | 'sink-too-far';
  message: string;
}

interface AuditRow {
  id: string;
  name: string;
  size: [number, number];
  service: string;
  buffet: boolean;
  wash: boolean;
  screens: number;
  allCounters: [number, number][];
  counters: [number, number][];
  unreachableCounters: [number, number][];
  prep: [number, number][];
  plating: [number, number][];
  sink: [number, number][];
  plates: [number, number][];
  unreachablePlates: [number, number][];
  sinks: [number, number][];
  unreachableSinks: [number, number][];
  washDrop: [number, number][];
  platesToCook: number | null;
  tablesToSink: number | null;
  sinkToPlates: number | null;
  sinkToCook: number | null;
  walls: [number, number][];
  wallsOutside: [number, number][];
  wallsInside: [number, number][];
  wallsByKitchen: [number, number][];
  floor: number;
  narrow: [number, number][];
  gate: [number, number][];
  errors: string[];
  warnings: AuditWarning[];
}

function pyAudit(levels: Record<string, unknown>[]): AuditRow[] {
  const script = `
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(${JSON.stringify(TOOLS)})))
import audit as A
items = json.loads(sys.stdin.read())
rows = []
for lv in items:
    a = A.audit(lv)
    a['errors'] = A.hard_errors(a)
    a['warnings'] = A.warnings(a)
    rows.append(a)
print(json.dumps(rows, ensure_ascii=False))
`;
  const out = execFileSync('python3', ['-I', '-c', script], {
    input: JSON.stringify(levels),
    encoding: 'utf-8',
  });
  return JSON.parse(out) as AuditRow[];
}

function readAllLevels(): Record<string, unknown>[] {
  return fs
    .readdirSync(DATA)
    .filter((f) => /^\d-\d\.json$/.test(f))
    .sort()
    .map((f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf-8')) as Record<string, unknown>);
}

function readRaw(id: string): Record<string, unknown> {
  return JSON.parse(fs.readFileSync(path.join(DATA, `${id}.json`), 'utf-8')) as Record<string, unknown>;
}

function setCell(lv: Record<string, unknown>, x: number, y: number, ch: string): Record<string, unknown> {
  const grid = [...(lv.grid as string[])];
  const row = grid[y]!;
  grid[y] = row.slice(0, x) + ch + row.slice(x + 1);
  return { ...lv, grid };
}

/** 已知警告清單：只允許既有問題；新關卡不能再加，舊關卡改好後要從這裡拿掉 */
const KNOWN_WARNINGS: Readonly<Record<string, readonly AuditWarning['code'][]>> = {
  // 重設計定案地圖：1-3 水槽旁無空檯面、1-4 水槽距離偏遠、1-5／1-6 水槽旁無空檯面且距離偏遠
  '1-3': ['no-sink-counter'],
  '1-4': ['sink-too-far'],
  '1-5': ['no-sink-counter', 'sink-too-far'],
  '1-6': ['no-sink-counter', 'sink-too-far'],
  // 後期大店客席和水槽隔一個畫面：髒盤先放中島，廚房的人接去洗（docs/levels/drafts/LATE_MAPS.md）
  '5-5': ['sink-too-far'],
  '5-6': ['sink-too-far'],
};

describe('W20：地圖檢查工具 docs/levels/tools/audit.py', () => {
  const all = readAllLevels();
  const rows = pyAudit(all);

  it('一定要過：現有 30 關每個 =、D、W 都走得到，且需要洗盤子的關都有水槽和盤架', () => {
    expect(rows).toHaveLength(30);
    for (const row of rows) {
      expect(row.errors, row.id).toEqual([]);
      expect(row.unreachableCounters, row.id).toEqual([]);
      expect(row.unreachablePlates, row.id).toEqual([]);
      expect(row.unreachableSinks, row.id).toEqual([]);
      if (row.wash) {
        expect(row.sinks.length, `${row.id} 缺 W`).toBeGreaterThan(0);
        expect(row.plates.length, `${row.id} 缺 D`).toBeGreaterThan(0);
        expect(row.washDrop.length, `${row.id} 洗好落點`).toBe(row.sinks.length + row.plates.length);
      }
    }
  });

  it('只列出來：已知清單與目前 30 關的水槽警告完全一致（新關不可新增，改好要拿掉）', () => {
    const actual: Record<string, string[]> = {};
    for (const row of rows) {
      if (row.warnings.length > 0) {
        actual[row.id] = row.warnings.map((w) => w.code).sort();
      }
    }
    const expected = Object.fromEntries(
      Object.entries(KNOWN_WARNINGS).map(([id, codes]) => [id, [...codes].sort()]),
    );
    expect(actual).toEqual(expected);
  });

  it('故意圍起 =、D、W 或拔掉水槽／盤架時，會明確報出關卡與座標', () => {
    const base = readRaw('1-3');
    const [baseRow] = pyAudit([base]);
    const [cx, cy] = baseRow!.counters[0]!;
    const [dx, dy] = baseRow!.plates[0]!;
    const [wx, wy] = baseRow!.sinks[0]!;

    const surround = (lv: Record<string, unknown>, x: number, y: number): Record<string, unknown> => {
      let cur = lv;
      for (const [ax, ay] of [
        [0, -1],
        [1, 0],
        [0, 1],
        [-1, 0],
      ] as const) {
        const nx = x + ax;
        const ny = y + ay;
        const grid = cur.grid as string[];
        if (ny >= 0 && ny < grid.length && nx >= 0 && nx < grid[ny]!.length) {
          cur = setCell(cur, nx, ny, '#');
        }
      }
      return cur;
    };

    const [badC, badD, badW, noW, noD] = pyAudit([
      surround(base, cx, cy),
      surround(base, dx, dy),
      surround(base, wx, wy),
      setCell(base, wx, wy, '='),
      setCell(base, dx, dy, '='),
    ]);

    expect(badC!.unreachableCounters).toContainEqual([cx, cy]);
    expect(badC!.errors.join('\n')).toContain(`1-3 空檯面 = (${cx}, ${cy}) 走不到`);

    expect(badD!.unreachablePlates).toContainEqual([dx, dy]);
    expect(badD!.errors.join('\n')).toContain(`1-3 盤架 D (${dx}, ${dy}) 走不到`);

    expect(badW!.unreachableSinks).toContainEqual([wx, wy]);
    expect(badW!.errors.join('\n')).toContain(`1-3 水槽 W (${wx}, ${wy}) 走不到`);

    expect(noW!.errors).toContain('1-3 需要洗盤子但沒有水槽 W');
    expect(noD!.errors).toContain('1-3 需要洗盤子但沒有盤架 D');
  });

  it('設備（T、O、Y、L、I、自助餐檯、輸送帶）不算空檯面；雙畫面、櫃檯、自助餐關卡皆能正確計算', () => {
    const byId = new Map(rows.map((r) => [r.id, r]));
    expect(byId.get('1-5')?.screens).toBe(2);
    expect(byId.get('1-6')?.screens).toBe(2);
    expect(byId.get('3-6')?.screens).toBe(2);
    expect(byId.get('1-5')?.wallsInside.length).toBeGreaterThan(0);
    expect(byId.get('3-5')?.wallsByKitchen.length).toBeGreaterThan(0);
    expect(byId.get('3-6')?.narrow.length).toBeGreaterThan(0);
    expect(byId.get('2-1')?.tablesToSink).toBeNull();

    const syntheticBuffet: Record<string, unknown> = {
      id: '9-9',
      name: '合成自助餐',
      service: 'buffet',
      features: { wash: true },
      spawns: [
        [2, 3],
        [3, 3],
        [2, 4],
        [3, 4],
      ],
      grid: ['#TOYLIa#', '#=....<#', '#D.==.W#', '#.,..,.#', '#.,t.,.E', '###h####'],
    };
    const [b] = pyAudit([syntheticBuffet]);
    expect(b!.buffet).toBe(true);
    expect(b!.errors).toEqual([]);
    // 只有 '=' 算空檯面（3 格）；T、O、Y、L、I、a、< 都不算
    expect(b!.allCounters).toEqual([
      [1, 1],
      [3, 2],
      [4, 2],
    ]);
    expect(b!.washDrop).toEqual([
      [1, 2],
      [6, 2],
    ]);
    expect(b!.tablesToSink).toBe(3);
  });
});
