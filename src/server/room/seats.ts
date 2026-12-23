import { NET, ROOM } from '../../shared/config.ts';
import type { Look } from '../../shared/look.ts';
import { randomSecret, sameSecret } from '../auth.ts';
import { isIdle, type RoomData, type SeatData } from './state.ts';

export interface Joiner {
  /** 合併後的 ID；沒註冊時等於 rawPid */
  pid: string;
  rawPid: string;
  keyHash: string;
  /** 資料庫確認過密鑰 */
  proven: boolean;
  /** 這個 ID 什麼時候建立的（真實時間）；還沒登記是 null */
  since: number | null;
  name: string;
  look: Look;
  token?: string | undefined;
}

/** moved：這個座位還給原本的人，現在坐著的要換位子 */
export type SeatChoice = { seat: SeatData; moved?: boolean } | { error: 'full' | 'denied' };

/** 斷線後過一下才發現，所以比離線時間早這麼多建立的 ID 也算「剛建立」 */
const JUST_MADE_MS = 60_000;

/**
 * 決定進來的人坐哪裡，並把座位登記到他名下。
 * hasSocket：那個座位現在還有沒有連線（切到背景也算有），有的話憑證搶不走。
 */
export function takeSeat(
  data: RoomData,
  who: Joiner,
  now: number,
  hasSocket: (seat: number) => boolean,
): SeatChoice {
  // 1. 同一個人回來：座位、角色、加入順序都不變
  const mine = data.seats.find((s) => s.pid === who.pid);
  if (mine) {
    if (!who.proven && !sameSecret(mine.keyHash, who.keyHash)) return { error: 'denied' };
    return { seat: settle(mine, who) };
  }
  // 座位被拿著憑證的人接走了，而原本的 ID 又回來：代表那不是同一支手機被清掉資料，是朋友點了網址列的連結
  const lent = data.seats.find(
    ({ prev }) => prev?.pid === who.pid && (who.proven || sameSecret(prev.keyHash, who.keyHash)),
  );
  if (lent) {
    Object.assign(lent, { token: randomSecret(), prev: null });
    return { seat: settle(lent, who), moved: true };
  }

  // 2. 帶著座位憑證、但 ID 不同：同一台裝置的儲存空間被清掉了（Messenger 內建瀏覽器）。
  //    憑證寫在網址裡，直接複製網址列的連結給朋友就會帶出去，所以只在這些情況認：正在玩、那個座位沒有
  //    連線、而且這個 ID 是離線之後才建立的（儲存空間清掉後，網頁一打開就會登記新的訪客）。
  //    早就有 ID 的是另一個人。在大廳（通常是傳連結的時候）換個座位沒有損失
  const token = who.token;
  if (token && !isIdle(data)) {
    const lost = data.seats.find((s) => sameSecret(s.token, token));
    const leftAt = data.epoch + (lost?.offSince ?? now);
    const other = who.since !== null && who.since < leftAt - JUST_MADE_MS;
    if (lost && !other && !hasSocket(lost.i)) {
      Object.assign(lost, {
        token: randomSecret(),
        prev: lost.prev ?? { pid: lost.pid, keyHash: lost.keyHash },
      });
      return { seat: settle(lost, who) };
    }
  }

  // 3. 空位
  for (let i = 0; i < ROOM.maxPlayers; i++) {
    if (!data.seats.some((s) => s.i === i)) {
      const seat: SeatData = {
        i,
        ...identity(who),
        token: randomSecret(),
        prev: null,
        order: data.nextOrder++,
        on: false,
        offSince: now,
        ready: false,
        loaded: false,
        seq: 0,
        left: false,
        waived: false,
        late: false,
      };
      data.seats.push(seat);
      return { seat };
    }
  }

  // 4. 滿了：已經主動離開的位子可以接手；在大廳時，離線太久的也讓出來
  const idle = data.phase === 'lobby' || data.phase === 'result';
  const spare = data.seats
    .filter((s) => !s.on && !hasSocket(s.i))
    .filter((s) => s.left || (idle && s.offSince !== null && now - s.offSince >= NET.seatStealMs))
    .sort((a, b) => Number(b.left) - Number(a.left) || (a.offSince ?? 0) - (b.offSince ?? 0))[0];
  if (!spare) return { error: 'full' };
  Object.assign(spare, { token: randomSecret(), prev: null });
  spare.order = data.nextOrder++;
  spare.ready = false;
  return { seat: settle(spare, who) };
}

const identity = ({ pid, rawPid, keyHash, name, look }: Joiner) => ({ pid, rawPid, keyHash, name, look });

function settle(seat: SeatData, who: Joiner): SeatData {
  // 換了一個頁面，素材要重新確認載完
  return Object.assign(seat, identity(who), { left: false, loaded: false });
}
