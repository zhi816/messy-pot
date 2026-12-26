import type { LevelMap } from '../../../shared/levels/types.ts';
import { type Box, freest, type Placed, type Side } from './bubbles.ts';
import { cellPixels, type Point, project, railHeight, TILE, TOP, type View, worldX, worldZ } from './view.ts';

/** 名牌多高（還沒乘介面倍率） */
const TAG_H = 15;
/** 名牌的人：站在哪裡、名牌多寬（像素） */
export interface Tagged {
  seat: number;
  x: number;
  z: number;
  w: number;
}
export interface TagScene {
  view: View;
  u: number;
  /** 下緣瀏海 */
  bottom: number;
  /** 角色縮成幾倍 */
  size: number;
  /** 泡泡、角落按鈕、火候：不要蓋住 */
  taken: readonly Box[];
  /** 砧板的檯面：切到一半看不到進度，比一般的更不能蓋 */
  boards: readonly Box[];
}

/** 這張地圖上每塊砧板的檯面在畫面上的框 */
export function boardTops(view: View, { grid, stations }: LevelMap): Box[] {
  const w = (cellPixels(view) * 0.33) / TILE;
  return stations
    .filter((s) => s.kind === 'board')
    .map((s) => {
      const [x, z] = [worldX(grid.w, s.x), worldZ(grid.h, s.y)];
      const [a, b] = [project(view, x, TOP, z - 0.33), project(view, x, TOP, z + 0.33)];
      return { x: a.x - w, y: a.y, w: w * 2, h: b.y - a.y };
    });
}

/** 一個人從頭到腳在畫面上的框 */
export function bodyBox(view: View, x: number, z: number, size: number): Box {
  const [top, foot] = [project(view, x, 1.02 * size, z), project(view, x, 0, z)];
  const half = (cellPixels(view) * 0.3 * size) / TILE;
  return { x: foot.x - half, y: top.y, w: half * 2, h: foot.y - top.y };
}

/**
 * 每個人的名牌放哪裡：平常在腳下，擋到砧板、泡泡、別人時換到頭上或旁邊。
 * people 照先後順序挑位子，自己排第一個。spots 記住上次選的，名牌才不會跳來跳去
 */
export function placeTags(people: readonly Tagged[], s: TagScene, spots: Map<number, number>): Box[] {
  const { view, u, size } = s;
  const h = TAG_H * u;
  const floor = view.height - s.bottom - railHeight(u) - h - 2;
  const bodies = people.map((p) => bodyBox(view, p.x, p.z, size));
  const middle = (b: Box): Point => ({ x: b.x + b.w / 2, y: b.y + b.h / 2 });
  const placed: Box[] = [];
  for (const [i, p] of people.entries()) {
    const foot = project(view, p.x, 0, p.z + 0.27 * size);
    const top = project(view, p.x, 1.02 * size, p.z);
    const at = (x: number, y: number): Box => ({
      x: Math.min(view.width - p.w - 2, Math.max(2, x - p.w / 2)),
      y: Math.min(floor, Math.max(2, y)),
      w: p.w,
      h,
    });
    const boxes = [
      at(foot.x, foot.y),
      at(top.x, top.y - 13 * u),
      at(foot.x - 32 * u, foot.y - 12 * u),
      at(foot.x + 32 * u, foot.y - 12 * u),
      at(foot.x - 48 * u, foot.y),
      at(foot.x + 48 * u, foot.y),
      // 前後左右都有人時，往頭上再高一排
      at(top.x, top.y - 29 * u),
      at(top.x - 20 * u, top.y - 29 * u),
      at(top.x + 20 * u, top.y - 29 * u),
    ];
    const others = bodies.filter((_, k) => k !== i);
    // 砧板和別人的身體算兩倍，寧可離自己遠一點也不要蓋住
    const solid = [...s.boards, ...others];
    const avoid = [...s.taken, ...placed, ...placed, ...solid, ...solid];
    const k = freest(boxes, avoid, spots.get(p.seat), middle(bodies[i]!), others.map(middle));
    spots.set(p.seat, k);
    placed.push(boxes[k]!);
  }
  return placed;
}

/** 喊話的泡泡多高（還沒乘介面倍率）；尖角留多長 */
export const SHOUT_H = 26;
const SHOUT_TAIL = 7;
/** 往上再高一排是多少 */
const SHOUT_ROW = 19;

export interface ShoutScene extends Omit<TagScene, 'boards'> {
  /** 左右瀏海 */
  left: number;
  right: number;
  /** 食材箱：看不到圖示就不知道要拿什麼 */
  crates: readonly Box[];
}

/**
 * 喊話放哪裡：平常在頭上，擋到名牌、訂單、按鈕、別人或食材箱時，換到左右兩邊或再高一點。
 * people 是正在喊的人；everyone 是場上所有人的位置。spots 記住這一句選了哪裡，走路時才不會跳來跳去
 */
export function placeShouts(
  people: readonly Tagged[],
  everyone: readonly Tagged[],
  s: ShoutScene,
  spots: Map<number, number>,
): Placed[] {
  const { view, u, size } = s;
  const h = SHOUT_H * u;
  const floor = view.height - s.bottom - railHeight(u) - h - 2;
  const placed: Placed[] = [];
  for (const p of people) {
    const body = bodyBox(view, p.x, p.z, size);
    const middle = body.x + body.w / 2;
    // 頭大約佔上面六成
    const face: Box = { ...body, h: body.h * 0.62 };
    const at = (x: number, y: number, side: Side): Placed => ({
      id: String(p.seat),
      side,
      x: Math.min(view.width - s.right - p.w - 4, Math.max(s.left + 4, x)),
      y: Math.min(floor, Math.max(4, y)),
      w: p.w,
      h,
    });
    const up = body.y - SHOUT_TAIL * u - h;
    const beside = body.y + face.h / 2 - h / 2;
    const gap = SHOUT_TAIL * u;
    const x = middle - p.w / 2;
    const row = SHOUT_ROW * u;
    const under = body.y + body.h + gap;
    // 由近到遠：頭上、左右兩邊、再高一點、腳下
    const boxes: Placed[] = [at(x, up, 'above')];
    for (const lean of [0.34, 0.6])
      for (const way of [-1, 1]) boxes.push(at(x + way * lean * p.w, up, 'above'));
    for (const lift of [0, 1, -1, -2]) {
      boxes.push(at(body.x + body.w + gap, beside - lift * row, 'right'));
      boxes.push(at(body.x - gap - p.w, beside - lift * row, 'left'));
    }
    for (const lift of [1, 2])
      for (const lean of [0, -0.34, 0.34, -0.7, 0.7])
        boxes.push(at(x + lean * p.w, up - lift * row, 'above'));
    for (const drop of [0, 1])
      for (const lean of [0, -0.34, 0.34, -0.7, 0.7])
        boxes.push(at(x + lean * p.w, under + drop * row, 'below'));
    const others = everyone.filter((o) => o.seat !== p.seat).map((o) => bodyBox(view, o.x, o.z, size));
    // 字疊字最難讀，算三倍；自己的臉算兩倍
    const words = [...s.taken, ...placed];
    const avoid = [...words, ...words, ...words, face, face, ...others, ...s.crates];
    const k = freest(boxes, avoid, spots.get(p.seat));
    spots.set(p.seat, k);
    placed.push(boxes[k]!);
  }
  return placed;
}
