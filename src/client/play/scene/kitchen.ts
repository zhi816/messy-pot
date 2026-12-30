import type { LevelDef, LevelMap, Station, TableDef, VenueId } from '../../../shared/levels/types.ts';
import { BADGE_LIFT } from '../model/bubble-plan.ts';
import { seatFacingYaw } from '../model/guests.ts';
import { seatTableWood, stockPairColor } from '../model/seating.ts';
import { facing, standsIn, wholeMap } from '../model/seats.ts';
import { TILE, TOP, worldX, worldZ } from '../model/view.ts';
import { breadingShape, foodShape, stackShape, type Ware } from './food.ts';
import type { Kit } from './kit.ts';
import { ball, box, dice, disc, fuse, grounded, keepFaces, pill, put, ring, type Shape } from './shape.ts';

/**
 * 一關的廚房：地板、牆、設備合成一塊不動的模型，畫一次就好。
 * 會變的東西（鍋裡的料、檯面上的菜、客人）由 play-view.ts 另外畫。
 */

/** 每種設備上，東西放在多高 */
export function topHeight(s: Station): number {
  if (s.kind === 'board') return 0.575;
  if (s.kind === 'table' || s.kind === 'chair') return 0.4;
  if (s.kind === 'belt') return 0.5;
  if (s.kind === 'stove') return s.item === 'boil' ? 0.7 : s.item === 'pour' ? 0.55 : 0.57;
  return TOP;
}

/** 椅面高度 */
export const CHAIR = 0.2;

/** 進度環、提示要浮在多高 */
export const badgeHeight = (s: Station): number =>
  s.kind === 'table' || s.kind === 'chair' ? 1.0 : topHeight(s) + BADGE_LIFT;

const METAL = '#b9c4c8';
const DARK = '#4a4340';

/** 煎台：整塊黑鐵板 */
const griddle = (): Shape =>
  fuse(
    put(box(0.7, 0.07, 0.66, 0.02, METAL), { y: 0.535 }),
    put(box(0.6, 0.012, 0.54, 0.006, '#57504d'), { y: 0.57, z: -0.02 }),
    put(box(0.6, 0.02, 0.035, 0.008, '#8d989c'), { y: 0.572, z: 0.285 }),
    ...[-0.2, 0, 0.2].map((x) =>
      put(disc(0.032, 0.024, '#ef5a45', 0.008), { x, y: 0.4, z: 0.37, rx: Math.PI / 2 }),
    ),
  );

/** 炒鍋：半球形的鍋加長柄 */
const wok = (): Shape =>
  fuse(
    put(ring(0.2, 0.028, DARK, 20), { y: 0.535 }),
    put(ball(0.27, '#5d5552', 20), { y: 0.6, s: [1, 0.3, 1] }),
    put(disc(0.245, 0.01, '#3b3533', 0.004, 0.245, 22), { y: 0.597 }),
    put(ring(0.262, 0.014, '#6d6460', 24), { y: 0.605 }),
    put(pill(0.026, 0.2, '#b9763f', 10), { x: 0.27, y: 0.64, z: 0.19, rz: Math.PI / 2, ry: -0.6 }),
    ...[-0.15, 0.15].map((x) =>
      put(disc(0.032, 0.024, '#f7c95b', 0.008), { x, y: 0.4, z: 0.37, rx: Math.PI / 2 }),
    ),
  );

/** 炸爐：方形油槽 */
const fryer = (): Shape =>
  fuse(
    put(box(0.62, 0.1, 0.56, 0.03, METAL), { y: 0.55 }),
    put(box(0.5, 0.012, 0.42, 0.005, '#edb84a'), { y: 0.6 }),
    put(box(0.54, 0.02, 0.46, 0.008, '#8d989c'), { y: 0.594 }),
    put(pill(0.018, 0.22, DARK, 8), { x: 0.2, y: 0.66, z: 0.3, rx: 1.1 }),
    put(disc(0.036, 0.024, '#ef5a45', 0.008), { y: 0.4, z: 0.37, rx: Math.PI / 2 }),
  );

/** 飲料機：上面一桶奶茶，前面放杯子 */
export const drinks = (): Shape =>
  fuse(
    put(box(0.58, 0.46, 0.26, 0.06, '#f2705a'), { y: 0.75, z: -0.17 }),
    put(disc(0.19, 0.16, '#d9a877', 0.03, 0.17), { y: 0.97, z: -0.15 }),
    put(disc(0.2, 0.04, '#fffaf1', 0.015), { y: 1.12, z: -0.15 }),
    put(box(0.4, 0.09, 0.03, 0.014, '#fffaf1'), { y: 0.87, z: -0.03 }),
    put(box(0.12, 0.08, 0.1, 0.02, DARK), { y: 0.78, z: 0 }),
    put(box(0.34, 0.02, 0.26, 0.008, METAL), { y: 0.53, z: 0.14 }),
  );

/** 店面裡的飲料機：和店面裡那台同樣子，紅機身、白邊、兩個出水口和兩個杯子 */
const soda = (): Shape =>
  fuse(
    put(box(0.62, 0.46, 0.3, 0.06, '#bd5c48'), { y: 0.76, z: -0.14 }),
    put(box(0.62, 0.035, 0.3, 0.016, '#f1e8d6'), { y: 1.0, z: -0.14 }),
    put(box(0.5, 0.14, 0.03, 0.014, '#f1e8d6'), { y: 0.87, z: 0.02 }),
    ...[-0.15, 0.15].flatMap((x) => [
      put(box(0.08, 0.1, 0.1, 0.02, DARK), { x, y: 0.75, z: 0.04 }),
      put(disc(0.078, 0.16, '#d8402f', 0.012, 0.058), { x, y: 0.625, z: 0.13 }),
      put(disc(0.062, 0.02, '#5a3020', 0.004), { x, y: 0.705, z: 0.13 }),
      put(pill(0.012, 0.1, '#fbf7ee', 8), { x: x + 0.035, y: 0.75, z: 0.13, rz: -0.4 }),
    ]),
    put(box(0.6, 0.03, 0.26, 0.012, METAL), { y: 0.53, z: 0.11 }),
  );

/** 磚窯：磚拱、黑窯口、裡面的火光。食譜的「烤」是整片放進去，不能像煎台 */
const brickOven = (): Shape =>
  fuse(
    put(box(0.72, 0.12, 0.58, 0.02, '#8d5c45'), { y: 0.56 }),
    put(ball(0.36, '#bd8465', 20), { y: 0.62, s: [1, 0.92, 0.8] }),
    put(disc(0.22, 0.04, '#d9c6ac', 0.008, 0.22, 20), { y: 0.66, z: 0.27, rx: Math.PI / 2 }),
    put(disc(0.17, 0.04, '#3b3533', 0.006, 0.17, 20), { y: 0.66, z: 0.29, rx: Math.PI / 2 }),
    put(ball(0.08, '#f7a13b', 12), { y: 0.62, z: 0.28, s: [1.5, 0.7, 0.5] }),
    put(box(0.46, 0.04, 0.12, 0.012, '#d9c6ac'), { y: 0.56, z: 0.31 }),
    put(box(0.12, 0.2, 0.12, 0.02, '#8d5c45'), { y: 0.98, z: -0.06 }),
  );

/** 砧板和刀。工作站上的刀太小、板子和檯面同色，縮成小圖看不出來，所以另外做一塊 */
const boardAndKnife = (): Shape =>
  fuse(
    put(box(0.62, 0.07, 0.42, 0.035, '#c98a52'), { y: 0.035 }),
    put(
      fuse(
        put(box(0.44, 0.035, 0.17, 0.016, '#e4ebee'), { x: 0.06, y: 0.1 }),
        put(box(0.26, 0.055, 0.075, 0.025, '#4f7185'), { x: -0.28, y: 0.105, z: -0.045 }),
      ),
      { ry: 0.55, x: 0.02, y: 0.01 },
    ),
  );

/** 只留 y 以上的面，並移到原點正上方：從整座爐子拿出上面的鍋子 */
function above(s: Shape, y: number): Shape {
  const cut = keepFaces(s, (low) => low >= y);
  const [lo, hi] = [
    [9, 9, 9],
    [-9, -9, -9],
  ];
  for (let k = 0; k < cut.p.length; k++) {
    lo[k % 3] = Math.min(lo[k % 3]!, cut.p[k]!);
    hi[k % 3] = Math.max(hi[k % 3]!, cut.p[k]!);
  }
  return put(cut, { x: -(lo[0]! + hi[0]!) / 2, y: -lo[1]!, z: -(lo[2]! + hi[2]!) / 2 });
}

const MACHINES: Readonly<Record<string, () => Shape>> = {
  炒: wok,
  煎: griddle,
  炸: fryer,
  裝: drinks,
  飲料機: soda,
  烤: brickOven,
};

/** 一個步驟在哪種設備上做：整台，關卡縮圖用 */
export const machineShape = (kit: Kit, step: string, venue: VenueId): Shape => {
  if (step === '煮') return kit.piece('stove_pot', venue);
  if (step === '沾粉') return fuse(kit.piece('counter', venue), put(breadingShape(kit), { y: TOP }));
  if (step === '包') return fuse(kit.piece('counter', venue), assembleMat());
  const machine = MACHINES[step];
  return machine ? fuse(kit.piece('counter', venue), machine()) : kit.piece('board', venue);
};

/** 食譜欄的廚具小圖：每個步驟用哪一樣，和廚房裡的是同一個模型 */
export const toolShape = (kit: Kit, step: string): Shape => {
  if (step === '煮') return above(kit.piece('stove_pot', 'alley-diner'), 0.53);
  if (step === '沾粉') return breadingShape(kit);
  if (step === '包') return put(assembleMat(), { y: -TOP });
  const machine = MACHINES[step];
  return machine ? above(machine(), 0.5) : boardAndKnife();
};

/** 木箱，裡面堆著看得到的食材 */
export function crate(kit: Kit, item: string): Shape {
  const food = foodShape(kit, item);
  const wood = '#c98f55';
  const spots: [number, number, number][] = [
    [-0.13, 0.66, -0.1],
    [0.13, 0.66, -0.1],
    [-0.13, 0.66, 0.11],
    [0.13, 0.66, 0.11],
    [0, 0.72, 0.01],
  ];
  return fuse(
    put(box(0.6, 0.02, 0.54, 0.008, '#8e5f36'), { y: 0.55 }),
    ...[-1, 1].flatMap((s) => [
      put(box(0.64, 0.075, 0.04, 0.014, wood), { y: 0.57, z: s * 0.27 }),
      put(box(0.64, 0.06, 0.04, 0.014, '#dba66b'), { y: 0.655, z: s * 0.27 }),
      put(box(0.04, 0.075, 0.54, 0.014, wood), { x: s * 0.31, y: 0.57 }),
      put(box(0.04, 0.06, 0.54, 0.014, '#dba66b'), { x: s * 0.31, y: 0.655 }),
    ]),
    ...spots.map(([x, y, z], k) => put(food, { x, y: y - 0.07, z, ry: k * 1.3, s: k === 4 ? 1.25 : 1.1 })),
  );
}

/** 外場地板：溫木色棋盤格，和內場磁磚一眼分得出來（頂面 y = 0） */
const diningFloor = (odd: boolean): Shape =>
  put(box(TILE, 0.04, TILE, 0.008, odd ? '#d8c2a0' : '#c9b08a'), { y: -0.02 });

/** 雙畫面之間的門墊：沿換區方向拉長成門檻，蓋到兩側前一格（問題 58 的兩格判定） */
const doorMat = (axis: 'x' | 'y'): Shape =>
  put(box(axis === 'x' ? 1.62 : 0.62, 0.018, axis === 'y' ? 1.62 : 0.62, 0.008, '#d9a877'), {
    y: 0.01,
  });

/** 椅子：低座墊加矮靠背，背朝桌子對面才看得出面向 */
const chairShape = (): Shape =>
  fuse(
    put(box(0.42, CHAIR, 0.42, 0.04, '#b9763f'), { y: CHAIR / 2 }),
    put(box(0.42, 0.24, 0.07, 0.02, '#9e6030'), { y: CHAIR + 0.11, z: -0.18 }),
  );

/** 入口門框（門片和亮光動畫在 play-view.ts） */
const doorFrame = (): Shape =>
  fuse(
    put(box(0.72, 0.08, 0.72, 0.02, '#8e5f36'), { y: 0.04 }),
    put(box(0.08, 0.95, 0.08, 0.02, '#6b452a'), { x: -0.32, y: 0.475 }),
    put(box(0.08, 0.95, 0.08, 0.02, '#6b452a'), { x: 0.32, y: 0.475 }),
    put(box(0.72, 0.08, 0.1, 0.02, '#6b452a'), { y: 0.95 }),
  );

/** 冷藏櫃替代模型（R）：淡藍白機身＋玻璃門＋配對色頂條，一眼看出是冰小菜的地方 */
export function coolerCabinet(item: string | undefined, pairIdx = 0): Shape {
  const pair = stockPairColor(item, pairIdx);
  return fuse(
    put(box(0.68, 0.94, 0.56, 0.04, '#d8ecf2'), { y: 0.47, z: -0.04 }),
    put(box(0.68, 0.09, 0.58, 0.02, pair.fill), { y: 0.97, z: -0.03 }),
    put(box(0.56, 0.46, 0.04, 0.02, '#9cd0e0'), { y: 0.68, z: 0.24 }),
    put(box(0.46, 0.34, 0.02, 0.01, '#ebf8fc'), { y: 0.68, z: 0.23 }),
    put(box(0.32, 0.06, 0.04, 0.012, pair.fill), { y: 0.72, z: 0.248 }),
    put(box(0.32, 0.06, 0.04, 0.012, '#7ac982'), { y: 0.59, z: 0.248 }),
    put(box(0.035, 0.22, 0.045, 0.012, METAL), { x: 0.23, y: 0.68, z: 0.27 }),
    put(box(0.56, 0.06, 0.48, 0.015, pair.edge), { y: 0.03, z: -0.04 }),
  );
}

/** 倉庫補貨箱架替代模型（U）：木頭貨架上放著配對顏色的紙箱 */
export function supplyRack(item: string | undefined, pairIdx = 0): Shape {
  const pair = stockPairColor(item, pairIdx);
  const cargo = (x: number, y: number, z: number, s = 1) =>
    fuse(
      put(box(0.28 * s, 0.2 * s, 0.24 * s, 0.02, '#c79458'), { x, y, z }),
      put(box(0.29 * s, 0.045 * s, 0.07 * s, 0.008, pair.fill), { x, y: y + 0.09 * s, z }),
      put(box(0.06 * s, 0.205 * s, 0.25 * s, 0.008, pair.fill), { x, y, z }),
    );
  return fuse(
    put(box(0.7, 0.05, 0.62, 0.015, '#9b6a42'), { y: 0.52 }),
    put(box(0.7, 0.04, 0.62, 0.012, pair.fill), { y: 0.545 }),
    cargo(-0.15, 0.66, -0.08, 1),
    cargo(0.16, 0.66, 0.08, 0.92),
    cargo(0, 0.85, -0.02, 0.85),
  );
}

/** 候位區地墊（H，可走）：珊瑚橘歡迎地墊 */
export const hostMat = (): Shape =>
  fuse(
    put(box(0.68, 0.016, 0.68, 0.02, '#e3966e'), { y: 0.008 }),
    put(box(0.56, 0.02, 0.56, 0.015, '#f5c7a2'), { y: 0.01 }),
  );

/** 組裝檯（A，2-5）：竹捲簾墊＋白飯海苔提示 */
export const assembleMat = (): Shape =>
  fuse(
    put(box(0.62, 0.024, 0.56, 0.014, '#d9b574'), { y: TOP + 0.012 }),
    put(box(0.46, 0.026, 0.1, 0.01, '#8c6632'), { y: TOP + 0.014, z: -0.18 }),
    put(box(0.46, 0.026, 0.1, 0.01, '#8c6632'), { y: TOP + 0.014, z: 0.18 }),
    put(box(0.24, 0.02, 0.2, 0.008, '#365038'), { y: TOP + 0.026 }),
  );

/** 備餐檯（N，2-5）：橘金大托盤底，標示這裡可以暫存與一次端 3 份 */
export const prepTray = (): Shape =>
  fuse(
    put(box(0.68, 0.04, 0.62, 0.02, '#c87f2d'), { y: TOP + 0.02 }),
    put(box(0.6, 0.025, 0.54, 0.012, '#f9d89c'), { y: TOP + 0.036 }),
  );

/** 攤位架（J，2-5）：校門口紅白遮條＋層架，容量 6 份 */
/** 送菜梯（1-5、1-6 共用排雙向傳遞） */
const dumbwaiterShape = (): Shape =>
  fuse(
    put(box(0.84, 0.92, 0.78, 0.03, '#8f5e3b'), { y: 0.46 }),
    put(box(0.68, 0.44, 0.68, 0.02, '#e6c592'), { y: 0.56 }),
    put(box(0.76, 0.06, 0.82, 0.015, '#5e3c24'), { y: 0.94 }),
    put(box(0.24, 0.04, 0.08, 0.01, '#d9b54a'), { y: 0.82, z: 0.36 }),
  );

/** 樓梯踏階（1-5、1-6、2-6） */
const stairsFloor = (): Shape =>
  fuse(
    put(box(TILE, 0.05, TILE, 0.008, '#c9a67c'), { y: -0.025 }),
    put(box(TILE * 0.96, 0.03, TILE * 0.22, 0.006, '#a57c52'), { y: 0.015, z: -0.32 }),
    put(box(TILE * 0.96, 0.03, TILE * 0.22, 0.006, '#b0865a'), { y: 0.015, z: -0.06 }),
    put(box(TILE * 0.96, 0.03, TILE * 0.22, 0.006, '#a57c52'), { y: 0.015, z: 0.2 }),
    put(box(TILE * 0.96, 0.03, TILE * 0.22, 0.006, '#b0865a'), { y: 0.015, z: 0.4 }),
  );

/** 路邊機車剪影（不含底板，給已烘焙黃格線的新店面用） */
export const scooterShape = (): Shape =>
  fuse(
    put(box(0.32, 0.26, 0.66, 0.05, '#e85f4b'), { y: 0.24, x: -0.04 }),
    put(box(0.28, 0.14, 0.32, 0.03, '#33363b'), { y: 0.39, x: -0.04, z: -0.08 }),
    put(box(0.46, 0.05, 0.06, 0.015, '#c4cad1'), { y: 0.48, x: -0.04, z: 0.24 }),
    put(box(0.14, 0.18, 0.18, 0.03, '#222428'), { y: 0.12, x: -0.04, z: 0.24 }),
    put(box(0.14, 0.18, 0.18, 0.03, '#222428'), { y: 0.12, x: -0.04, z: -0.24 }),
  );

/** 路邊機車停車格＋簡易小機車（2-3） */
const curbShape = (): Shape =>
  fuse(
    put(box(TILE * 0.94, 0.06, TILE * 0.94, 0.01, '#585c63'), { y: -0.01 }),
    put(box(TILE * 0.82, 0.012, 0.06, 0.002, '#e6e1d3'), { y: 0.025, z: -0.38 }),
    put(box(TILE * 0.82, 0.012, 0.06, 0.002, '#e6e1d3'), { y: 0.025, z: 0.38 }),
    scooterShape(),
  );

export const stallRack = (): Shape =>
  fuse(
    put(box(0.7, 0.04, 0.62, 0.018, '#ef6a52'), { y: TOP + 0.02 }),
    put(box(0.62, 0.025, 0.52, 0.012, '#ebd0a6'), { y: TOP + 0.038 }),
    put(box(0.68, 0.08, 0.06, 0.015, '#ef6a52'), { y: TOP + 0.18, z: -0.26 }),
    put(box(0.04, 0.16, 0.04, 0.01, '#b9763f'), { x: -0.3, y: TOP + 0.1, z: -0.26 }),
    put(box(0.04, 0.16, 0.04, 0.01, '#b9763f'), { x: 0.3, y: TOP + 0.1, z: -0.26 }),
  );

/** 多格桌子暫時造型：大圓桌／小圓桌用圓面，長桌／方桌／吧檯／沙發座用矩形桌面（頂高 0.40） */
export function multiTableShape(table: TableDef, cloth: string, playerSeating = false): Shape {
  const [tw, th] = table.size;
  const useWood = playerSeating || table.kind === 'solo';
  const wood = useWood
    ? seatTableWood(table.seats ?? tw * th * 2)
    : { top: '#dba66b', edge: '#dba66b', base: '#8e5f36' };
  const trim = useWood ? wood.top : cloth;
  const round = ['round', 'banquet', 'big-round'].includes(table.kind);
  if (round) {
    const r = Math.min(tw, th) * TILE * 0.45;
    const top = fuse(
      disc(Math.min(0.24, r * 0.48), 0.03, wood.base, 0.012, Math.min(0.2, r * 0.4)),
      put(disc(Math.min(0.11, r * 0.22), 0.33, wood.edge, 0.012), { y: 0.02 }),
      put(disc(r, 0.05, wood.edge, 0.02, r, 28), { y: 0.33 }),
      put(disc(Math.max(0.08, r - 0.05), 0.022, trim, 0.009, Math.max(0.07, r - 0.06), 28), { y: 0.378 }),
    );
    // 長寬不一樣（3×2 的六人桌）就拉成橢圓，不然左右兩端的人離桌子太遠
    const short = Math.min(tw, th);
    return put(top, { s: [tw / short, 1, th / short] });
  }
  const bw = tw * TILE - 0.08;
  const bd = th * TILE - 0.08;
  return fuse(
    put(box(Math.max(0.24, bw - 0.22), 0.34, Math.max(0.24, bd - 0.22), 0.03, wood.base), { y: 0.17 }),
    put(box(bw, 0.06, bd, 0.02, wood.edge), { y: 0.366 }),
    put(box(Math.max(0.18, bw - 0.12), 0.018, Math.max(0.18, bd - 0.12), 0.008, trim), { y: 0.391 }),
  );
}

/** 客人的桌子：圓桌、桌布、椅子。客人坐在遠離走道的一側（seatOf） */
export const tableShape = (cloth: string): Shape =>
  fuse(
    disc(0.17, 0.03, '#8e5f36', 0.012, 0.13),
    put(disc(0.05, 0.33, '#a9743f', 0.012), { y: 0.02 }),
    put(disc(0.34, 0.05, '#dba66b', 0.02, 0.34, 26), { y: 0.33 }),
    put(disc(0.3, 0.022, cloth, 0.009, 0.29, 26), { y: 0.375 }),
  );

const DIR = [Math.PI, Math.PI / 2, 0, -Math.PI / 2] as const;
/** 輸送帶：前進方向畫箭頭，讓人一眼知道往哪送 */
const belt = (dir: 0 | 1 | 2 | 3): Shape =>
  put(
    fuse(
      put(box(0.6, 0.4, 0.75, 0.02, '#7f8b90'), { y: 0.22 }),
      put(box(0.5, 0.04, 0.75, 0.008, '#4d4a4a'), { y: 0.455 }),
      ...[-1, 1].map((s) => put(box(0.05, 0.1, 0.75, 0.016, '#f7c95b'), { x: s * 0.29, y: 0.46 })),
      ...[-1, 1].map((s) =>
        put(box(0.2, 0.008, 0.05, 0.003, '#f7e2a6', false), { x: s * 0.06, y: 0.478, z: 0, ry: s * 0.75 }),
      ),
    ),
    { ry: DIR[dir] },
  );

/** 不能走也不能用的格子：矮櫃，有些放盆栽 */
function block(hex: string, plant: boolean): Shape {
  const base = put(box(0.75, 0.44, 0.75, 0.05, hex), { y: 0.22 });
  if (!plant) return grounded(base, 0.4);
  return fuse(
    grounded(base, 0.4),
    put(disc(0.13, 0.17, '#e98a5b', 0.02, 0.17), { y: 0.44 }),
    ...[0, 1, 2, 3, 4].map((k) =>
      put(ball(0.11, k % 2 ? '#6cb65c' : '#8bc79b', 10), {
        x: Math.sin(k * 1.26) * 0.09,
        y: 0.7 + (k % 3) * 0.05,
        z: Math.cos(k * 1.26) * 0.09,
        s: [0.8, 1.2, 0.8],
      }),
    ),
  );
}

export interface KitchenModel {
  /** 不動的部分 */
  still: Shape;
  /** 後牆：照畫面高度沉到檯面後面（model/view.ts wallFor） */
  wall: Shape;
  /** 會移動的流理台：群組名稱 → 模型（位置以原位為準） */
  movers: ReadonlyMap<string, Shape>;
}

function equipment(kit: Kit, level: LevelDef, s: Station, turn: number): Shape {
  const venue = level.venue;
  const piece = (name: string) => kit.piece(name, venue);
  const own = (() => {
    switch (s.kind) {
      case 'board':
        return piece('board');
      case 'box':
        return fuse(piece('counter'), crate(kit, s.item!));
      case 'stove': {
        if (s.item === 'boil') return piece('stove_pot');
        const machine = { stirfry: wok, grill: griddle, fry: fryer, pour: drinks, bake: griddle }[
          s.item as 'fry'
        ];
        return fuse(piece('counter'), machine());
      }
      case 'dispenser': {
        if (s.stock) {
          const pair = stockPairColor(s.stock.item, s.stock.pairIdx);
          return fuse(piece('counter'), drinks(), put(box(0.64, 0.045, 0.62, 0.01, pair.fill), { y: 0.52 }));
        }
        return fuse(piece('counter'), drinks());
      }
      case 'cooler':
        return coolerCabinet(s.stock?.item ?? s.item, s.stock?.pairIdx ?? 0);
      case 'supply':
        return fuse(piece('counter'), supplyRack(s.stock?.item, s.stock?.pairIdx ?? 1));
      case 'bowls':
        return fuse(piece('counter'), put(box(0.56, 0.026, 0.56, 0.015, '#c9dde6'), { y: 0.525 }));
      case 'assemble':
        return fuse(piece('counter'), assembleMat());
      case 'prep':
        return fuse(piece('counter'), prepTray());
      case 'stall':
        return fuse(piece('counter'), stallRack());
      case 'dumbwaiter':
        return dumbwaiterShape();
      case 'curb':
        return curbShape();
      case 'breading':
        return fuse(piece('counter'), put(breadingShape(kit), { y: TOP }));
      case 'buffet':
        return piece('counter');
      case 'plates':
        // 原盤子位不放墊子，就是一般檯面
        return piece('counter');
      case 'sink':
        return piece('sink');
      case 'serve':
        return piece('pass_bell');
      case 'trash':
        return piece('bin');
      case 'table':
        return tableShape(kit.palette(venue).pal.awning ?? '#ef6a52');
      case 'chair':
        return chairShape();
      case 'entrance':
        return doorFrame();
      case 'belt':
        return belt(s.dir ?? 1);
      case 'door':
        return piece('divider');
      default:
        return piece('counter');
    }
  })();
  return s.kind === 'belt' || s.kind === 'table' ? own : put(own, { ry: turn });
}

/** 人行道的一塊磚（之後由外場地板的模型取代） */
const paving = (odd: boolean): Shape =>
  put(box(TILE, 0.06, TILE, 0.012, odd ? '#cfc9ba' : '#d9d3c5'), { y: -0.03 });
/** 客人站的那幾排外面，兩邊多鋪幾格 */
function pavement(level: LevelDef, map: LevelMap): { x: number; y: number }[] {
  const { w, h } = map.grid;
  const stands = standsIn(level, wholeMap(map));
  const out: { x: number; y: number }[] = [];
  const more = 6;
  const add = (from: number, to: number, at: (k: number) => { x: number; y: number }) => {
    for (let k = from; k <= to; k++) out.push(at(k));
  };
  if (stands.some((s) => s.y < 0)) for (const y of [-1, -2]) add(-more, w + more, (x) => ({ x, y }));
  if (stands.some((s) => s.y > h - 1)) for (const y of [h, h + 1]) add(-more, w + more, (x) => ({ x, y }));
  if (stands.some((s) => s.x < 0)) for (const x of [-1, -2]) add(0, h + 1, (y) => ({ x, y }));
  if (stands.some((s) => s.x > w - 1)) for (const x of [w, w + 1]) add(0, h - 1, (y) => ({ x, y }));
  return out;
}

export function buildKitchen(kit: Kit, level: LevelDef, map: LevelMap): KitchenModel {
  const { w, h } = map.grid;
  const venue = level.venue;
  const roll = dice(level.index * 7 + 3);
  const still: Shape[] = [];
  const movers = new Map<string, Shape[]>();
  const place = (shape: Shape, x: number, y: number) => put(shape, { x: worldX(w, x), z: worldZ(h, y) });
  const floors = [kit.piece('floor', venue), kit.piece('floor', venue, true)] as const;
  const walls = ['wall', 'wall_window', 'wall', 'wall_shelf'].map((name) => kit.piece(name, venue));
  const wood = kit.palette(venue).pal.woodDark ?? '#b9763f';

  const tableCells = new Set<number>();
  for (const t of level.tables ?? []) {
    for (let dy = 0; dy < t.size[1]; dy++) {
      for (let dx = 0; dx < t.size[0]; dx++) {
        tableCells.add((t.at[1] + dy) * w + (t.at[0] + dx));
      }
    }
  }
  const cloth = kit.palette(venue).pal.awning ?? '#ef6a52';

  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const idx = y * w + x;
      const odd = (x + y) % 2 !== 0;
      const rawCh = level.map[y]?.[x];
      if (rawCh === '_') {
        still.push(place(paving(odd), x, y));
        continue;
      }
      still.push(
        place(
          rawCh === 'X' ? stairsFloor() : map.floor[idx] === 1 ? diningFloor(odd) : floors[(x + y) % 2]!,
          x,
          y,
        ),
      );
      const station = map.byCell.get(idx);
      if (station) {
        if (station.kind === 'table' && tableCells.has(idx)) continue;
        const turn = station.kind === 'chair' ? seatFacingYaw(map, station) : facing(map, x, y);
        const shape = place(equipment(kit, level, station, turn), x, y);
        if (station.mover) movers.set(station.mover, [...(movers.get(station.mover) ?? []), shape]);
        else still.push(shape);
      } else if (map.grid.walk[idx] === 0) {
        still.push(place(block(wood, roll() < 0.6), x, y));
      }
    }
  }
  const playerSeating = level.seating?.mode === 'player';
  for (const hc of map.hostCells ?? []) {
    still.push(place(hostMat(), hc % w, Math.floor(hc / w)));
  }
  level.tables?.forEach((t, tid) => {
    const cx = t.at[0] + (t.size[0] - 1) / 2;
    const cy = t.at[1] + (t.size[1] - 1) / 2;
    const isFeast = Boolean(level.feast && tid === level.feast.table);
    still.push(place(multiTableShape(t, isFeast ? '#b8252a' : cloth, playerSeating && !isFeast), cx, cy));
  });
  if (level.screens && level.screens.length >= 2 && level.doors) {
    const axis = level.screens[1]![0] !== level.screens[0]![0] ? 'x' : 'y';
    for (const [dx, dy] of level.doors) {
      still.push(place(doorMat(axis), dx, dy));
    }
  }
  // 後牆在最上排設備的後面，不佔格子
  const wall = Array.from({ length: w }, (_, x) => place(walls[(x * 3 + level.index) % 4]!, x, 0));
  // 櫃檯關的客人站在外面：腳下鋪一條人行道，一直鋪到畫面外
  for (const { x, y } of pavement(level, map)) still.push(place(paving((x + y) % 2 !== 0), x, y));
  // 地基：整間廚房像放在桌上的模型
  still.push(grounded(put(box(w * TILE + 0.16, 0.3, h * TILE + 0.16, 0.06, wood), { y: -0.2 }), 0.01, 0.8));
  return {
    still: fuse(...still),
    wall: fuse(...wall),
    movers: new Map([...movers].map(([name, list]) => [name, fuse(...list)])),
  };
}

/** 水槽旁、盤架上疊著的乾淨容器 */
export const rackShape = (kit: Kit, level: LevelDef, n: number): Shape =>
  stackShape(kit, (level.container ?? 'plate') as Ware, n);
