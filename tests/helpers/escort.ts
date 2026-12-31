import { Q } from '../../src/shared/config.ts';
import { arrivalTick, poseAt } from '../../src/shared/motion.ts';
import { pickupCell, tableStandCell } from '../../src/shared/sim/escort.ts';
import type { Game } from '../../src/shared/sim/game.ts';
import type { HostAct } from './bot.ts';

/** 廚師現在的位置（格） */
export function chefAt(game: Game, seat: number): { x: number; y: number } {
  const pose = poseAt(game.chefs.get(seat)!.m, game.tick);
  return { x: pose.x / Q, y: pose.y / Q };
}

export const walking = (game: Game, seat: number): boolean => {
  const w = game.chefs.get(seat)?.m.w;
  return Boolean(w) && game.tick < arrivalTick(w!);
};

/** 模擬玩家照 Bot 的決定送帶位意圖 */
export function doHost(game: Game, seat: number, act: HostAct): void {
  if (act.do === 'seat') game.seatGroup(seat, act.gid, act.tid);
  else if (act.do === 'walk') game.move(seat, act.cell, game.tick);
  else if (act.do === 'lead') {
    if (act.cell !== null) game.move(seat, act.cell, game.tick);
    game.lead(seat, act.gid, act.on);
  }
}

const walkOut = (game: Game, seat: number, step: () => void): void => {
  for (let n = 0; n < 400 && walking(game, seat); n++) step();
};

/** 走過去接這一組，直到客人跟上（或走到了也沒接到） */
export function pickUp(game: Game, seat: number, gid: number, step = () => game.step()): boolean {
  const group = game.entities()[`h${gid}`] as { slot: number } | undefined;
  const host = group && game.level.seating?.host?.[group.slot];
  if (!host) return false;
  game.move(seat, pickupCell(game.map, chefAt(game, seat), host), game.tick);
  game.lead(seat, gid, true);
  walkOut(game, seat, step);
  step();
  return (game.entities()[`h${gid}`] as { by?: number; tr?: number[] } | undefined)?.tr !== undefined;
}

/** 接客人、走到桌邊、入座；回傳伺服器收不收 */
export function escort(
  game: Game,
  seat: number,
  gid: number,
  tid: number,
  step = () => game.step(),
): boolean {
  if (!pickUp(game, seat, gid, step)) return game.seatGroup(seat, gid, tid);
  const cell = tableStandCell(game.map, chefAt(game, seat), tid);
  if (cell !== null) game.move(seat, cell, game.tick);
  walkOut(game, seat, step);
  return game.seatGroup(seat, gid, tid);
}
