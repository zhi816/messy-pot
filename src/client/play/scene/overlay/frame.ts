import type { Json } from '../../../../shared/entities.ts';
import type { LevelDef, LevelMap, ScreenRect } from '../../../../shared/levels/types.ts';
import type { Look } from '../../../../shared/look.ts';
import { type Box, waitingBox } from '../../model/bubbles.ts';
import { coachSlot } from '../../model/coach.ts';
import { showsCoach } from '../../model/hud.ts';
import type { Mark } from '../../model/lessons.ts';
import type { OffScreenAlert } from '../../model/screens.ts';
import type { Insets, Point, View } from '../../model/view.ts';
import type { Walker } from '../../model/walkers.ts';

/** 一格畫面要畫什麼，和幾個檔案共用的小東西 */

export interface Person {
  seat: number;
  name: string;
  x: number;
  z: number;
  on: boolean;
  look?: Look;
  /** 手上拿的東西用哪張小圖 */
  holds?: string;
}
export interface OverlayFrame {
  dt: number;
  tick: number;
  view: View;
  level: LevelDef;
  map: LevelMap;
  entities: ReadonlyMap<string, Json>;
  people: readonly Person[];
  me: number;
  /** 自己中途才來，在等下一關 */
  waits: boolean;
  /** 介面倍率和瀏海：泡泡跟著縮放，也要避開角落的分數和按鈕 */
  u: number;
  safe: Insets;
  /** 雙畫面模式：泡泡用的局部鏡頭、目前畫面範圍、另一區的邊緣提示 */
  localView?: View;
  rect?: ScreenRect;
  /** 坐著的客人比原本的高多少（公尺） */
  tall?: number;
  /** 角色縮成幾倍；沒給就是原來的大小 */
  size?: number;
  alerts?: readonly OffScreenAlert[];
  /** 自己手上有東西時，右邊那顆「放下」占的位置（model/hold.ts） */
  hold?: Box;
  /** 自己夾菜、離開座位的客人（訂單代號 → 位置）：泡泡跟著他 */
  away?: ReadonlyMap<string, Walker>;
  /** 畫面上的廚師位置（格）；帶位的客人跟著這個位置排 */
  chefs?: readonly { seat: number; x: number; y: number }[];
  /** 教學要框起來的格子（問題 83） */
  marks?: readonly Mark[];
}

/** 上緣中間那一條字：等下一關的人看到還剩多久，教學關看到下一步 */
export const topNotes = ({ waits, u, safe }: OverlayFrame, width: number): Box[] =>
  waits ? [waitingBox(width, u, safe)] : [];

/** 教學提示的框（model/coach.ts 挑的，本來就避開客人的泡泡）：名牌和喊話也讓開 */
export const coachNotes = ({ waits, level, u, safe }: OverlayFrame, { width, height }: View): Box[] =>
  !waits && showsCoach(level) ? [coachSlot(level, width, height, u, safe)] : [];

/** 叫人結帳的泡泡在名單裡的代號，其他的是單號 */
export const PAYER = 'pay';
export type Head = Point & { chin: number };
