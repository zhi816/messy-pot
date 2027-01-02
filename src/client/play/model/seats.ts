import type { LevelDef, LevelMap, ScreenRect, Station } from '../../../shared/levels/types.ts';
import type { Side } from './bubbles.ts';
import { queueYaw, standFacingYaw } from './guests.ts';
import { cameraOf, GUEST, type Look, TILE, worldX, worldZ } from './view.ts';

/**
 * 客人在哪裡、菜放在哪裡。純計算，不碰 three.js。
 * 客人坐哪張椅子、站哪個位置由伺服器決定，這裡只把它換成公尺（ENTRANCE.md §2.6）。
 */
export interface Seat {
  x: number;
  y: number;
  z: number;
  /** 面朝哪裡（弧度） */
  ry: number;
}
/** 一位客人的固定位置。id：椅子（或沒有椅子的桌子）的 id，櫃檯的站位是 standId */
export interface Place extends Seat {
  id: string;
  /** 桌子或出餐口在他的哪一邊 */
  toward: Side;
}

export const standId = (k: number): string => `stand${k}`;
export const isStand = (id: string): boolean => id.startsWith('stand');
/** 單子、叫人結帳的客人坐哪裡或站哪裡 */
export const placeId = (at: string | undefined, stand: number | undefined): string =>
  stand === undefined ? (at ?? '') : standId(stand);

/** 設備正面朝哪裡：轉向站得到人的那一側，靠鏡頭的優先 */
export function facing(map: LevelMap, x: number, y: number): number {
  const { w, h, walk } = map.grid;
  const open = (cx: number, cy: number) => cx >= 0 && cy >= 0 && cx < w && cy < h && walk[cy * w + cx] === 1;
  if (open(x, y + 1)) return 0;
  if (open(x + 1, y)) return Math.PI / 2;
  if (open(x - 1, y)) return -Math.PI / 2;
  if (open(x, y - 1)) return Math.PI;
  return 0;
}

const colRow = (map: LevelMap, cell: number): [number, number] => [
  cell % map.grid.w,
  Math.floor(cell / map.grid.w),
];

/** 客人相對他那一格的位置。椅子就坐在格子上；沒有椅子的地圖坐在桌子後面、走道的對面 */
export function seatOf(map: LevelMap, s: Station): Seat {
  if (s.kind === 'chair') {
    const [tx, ty] = s.tableCell === undefined ? [s.x, s.y + 1] : colRow(map, s.tableCell);
    return { x: 0, y: 0.08, z: 0, ry: Math.atan2(tx - s.x, ty - s.y) };
  }
  const face = facing(map, s.x, s.y);
  const back = face + Math.PI;
  // 坐在靠鏡頭這一側的客人放低一點、坐遠一點，頭才不會擋住桌上的菜
  const near = Math.abs(Math.abs(face) - Math.PI) < 0.1;
  const far = near ? 0.47 : 0.36;
  return { x: Math.sin(back) * far, y: near ? -0.24 : 0.08, z: Math.cos(back) * far, ry: face };
}

const sideOf = (ry: number): Side => {
  const [dx, dz] = [Math.sin(ry), Math.cos(ry)];
  if (Math.abs(dx) > Math.abs(dz)) return dx > 0 ? 'right' : 'left';
  return dz > 0 ? 'below' : 'above';
};

/** 坐著或站著點餐的地方。有椅子的地圖，桌子本身不坐人 */
export const seatStations = (map: LevelMap): Station[] => {
  const chairs = map.stations.filter((s) => s.kind === 'chair');
  return chairs.length > 0 ? chairs : map.stations.filter((s) => s.kind === 'table');
};

/** 整張地圖當成一個畫面 */
export const wholeMap = (map: LevelMap): ScreenRect => [0, 0, map.grid.w, map.grid.h];

/** 客人站在最下面那一排（出餐口在畫面下緣）：泡泡都在食譜欄上面，那裡不能再放別的字 */
export const guestsBelow = (level: Pick<LevelDef, 'stand' | 'map'>): boolean =>
  (level.stand ?? []).some(([, y]) => y >= level.map.length);

/** 這個畫面看得到的站位（以畫面左上角那一格為 0,0）。站在畫面的轉角外面不算。look：這一關自己的鏡頭 */
export function standsIn(
  level: LevelDef,
  [ox, oy, w, h]: ScreenRect,
): { k: number; x: number; y: number; look?: Look }[] {
  const look = cameraOf(level);
  return (level.stand ?? []).flatMap(([sx, sy], k) => {
    const [x, y] = [sx - ox, sy - oy];
    const inX = x >= -0.5 && x <= w - 0.5;
    const inY = y >= -0.5 && y <= h - 0.5;
    return (inX && y >= -1 && y <= h) || (inY && x >= -1 && x <= w)
      ? [{ k, x, y, ...(look && { look }) }]
      : [];
  });
}

/** 這個畫面裡每個客人可能在的位置，原點在畫面正中央 */
export function placesOf(level: LevelDef, map: LevelMap, rect: ScreenRect = wholeMap(map)): Place[] {
  const [ox, oy, w, h] = rect;
  const sitting = seatStations(map)
    .filter((s) => s.x >= ox && s.x < ox + w && s.y >= oy && s.y < oy + h)
    .map((s): Place => {
      const at = seatOf(map, s);
      const [x, z] = [worldX(w, s.x - ox) + at.x, worldZ(h, s.y - oy) + at.z];
      return { id: s.id, x, y: at.y, z, ry: at.ry, toward: sideOf(at.ry) };
    });
  const standing = standsIn(level, rect).map(({ k, x, y }): Place => {
    const ry = (level.window ? queueYaw : standFacingYaw)(map, [x + ox, y + oy]);
    return { id: standId(k), x: worldX(w, x), y: 0, z: worldZ(h, y), ry, toward: outer(x, y, w, h) };
  });
  return [...sitting, ...standing];
}

/** 站在地圖外的客人，出餐口在他的哪一邊 */
const outer = (x: number, y: number, w: number, h: number): Side =>
  y < 0 ? 'below' : y > h - 1 ? 'above' : x < w / 2 ? 'right' : 'left';

/** 停在路邊的機車連騎士多高（公尺，theme-model.ts 的 RIDER）：泡泡在騎士頭上 */
export const SCOOTER_TOP = 1.05;
/** 騎士坐在停靠格中心往後多少（公尺）：泡泡和「不能蓋」的框對著騎士算 */
export const RIDER_BACK = 0.14;

/**
 * 路邊停靠格：機車的點單泡泡指著車（問題 89）。只給泡泡用，騎士做在店面裡；
 * y 讓泡泡把騎士的頭當成頭頂。廚師從右邊的騎樓交餐。
 */
export function curbsOf(map: LevelMap, [ox, oy, w, h]: ScreenRect = wholeMap(map)): Place[] {
  return map.stations
    .filter((s) => s.kind === 'curb' && s.x >= ox && s.x < ox + w && s.y >= oy && s.y < oy + h)
    .map((s) => ({
      id: s.id,
      x: worldX(w, s.x - ox),
      y: SCOOTER_TOP - GUEST.head,
      z: worldZ(h, s.y - oy) - RIDER_BACK,
      ry: 0,
      toward: 'right',
    }));
}

/** 站位滿了，新客人和等結帳的那位站在同一處：等結帳的往旁邊讓一點，兩張臉都看得到 */
export function shifted(p: Place): Place {
  const across = p.toward === 'above' || p.toward === 'below';
  const step = 0.45 * TILE * (p[across ? 'x' : 'z'] > 0 ? -1 : 1);
  return across ? { ...p, x: p.x + step } : { ...p, z: p.z + step };
}
