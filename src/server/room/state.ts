import { isOpen, LEVELS } from '../../shared/levels/index.ts';
import type { Look } from '../../shared/look.ts';
import type { ClockInfo, PauseInfo, Phase, ResultInfo, RoomState } from '../../shared/protocol.ts';
import type { Progress } from '../db/players.ts';

/** 一個座位。保留到房間關閉，斷線的人隨時可以接回（docs/tech/NETWORK.md §8.4） */
export interface SeatData {
  i: number;
  /** 玩家 ID（合併過的話是合併後的）與客戶端自稱的 ID；都不廣播 */
  pid: string;
  rawPid: string;
  keyHash: string;
  name: string;
  look: Look;
  /** 座位憑證 */
  token: string;
  /** 靠憑證換人坐之前是誰。原本的人回來就還給他（seats.takeSeat） */
  prev: { pid: string; keyHash: string } | null;
  /** 加入順序，決定誰是房主 */
  order: number;
  on: boolean;
  /** 離線的時間（伺服器時間） */
  offSince: number | null;
  ready: boolean;
  loaded: boolean;
  /** 已處理的最後一個意圖序號 */
  seq: number;
  /** 主動離開：關卡中先留著角色，回大廳才清掉 */
  left: boolean;
  /** onDisconnect = 'wait' 時，大家決定不等這個人了 */
  waived: boolean;
  /** 這一局開始後才進來：先等下一關，不上場、不算開局人數 */
  late: boolean;
}

/** 正在進行的這一局：誰從一開始就在、各自連著多久，用來判斷紀錄算不算 */
export interface RunData {
  id: string;
  crew: number;
  starters: { seat: number; pid: string; keyHash: string; name: string; ticks: number }[];
}

/** 房間的全部狀態。整包存進 Durable Object 的儲存空間，重啟後靠它接著跑。 */
export interface RoomData {
  code: string;
  /** 伺服器時間 0 對應的真實時間 */
  epoch: number;
  phase: Phase;
  level: string;
  seats: SeatData[];
  nextOrder: number;
  /** 被踢的玩家 ID，不能再進來 */
  kicked: string[];
  clock: ClockInfo;
  /** loading：最晚等到什麼時候；countdown：什麼時候開始 */
  loadBy: number | null;
  startAt: number | null;
  pause: PauseInfo | null;
  /** 按了暫停的座位 */
  pausedBy: number | null;
  pausedAt: number | null;
  /** 從什麼時候開始沒有人連著／在等人 */
  emptySince: number | null;
  waitSince: number | null;
  run: RunData | null;
  result: ResultInfo | null;
  /** 玩家 ID → 進度。資料庫連不上時，這個房間仍記得剛剛打過的關 */
  progress: Record<string, Progress>;
  /** 從什麼時候開始整個房間沒有人 */
  idleSince: number | null;
}

export function newRoom(code: string, epoch: number): RoomData {
  return {
    code,
    epoch,
    phase: 'lobby',
    level: LEVELS[0]!.id,
    seats: [],
    nextOrder: 1,
    kicked: [],
    clock: { k: 0, at: 0, run: false },
    loadBy: null,
    startAt: null,
    pause: null,
    pausedBy: null,
    pausedAt: null,
    emptySince: null,
    waitSince: null,
    run: null,
    result: null,
    progress: {},
    idleSince: 0,
  };
}

/** 房主 = 連線中最早加入的人。原房主回來就自動拿回權限。開局後等待中的人不能當房主 */
export function hostOf(data: RoomData): number {
  let host: SeatData | null = null;
  for (const seat of data.seats) {
    if (!seat.on) continue;
    if (data.run && !isIdle(data) && !inRun(data, seat)) continue;
    if (!host || seat.order < host.order) host = seat;
  }
  return host?.i ?? -1;
}

/** 現在能選的關：在場所有人解鎖的聯集，不含還沒開放的。只斷線的人仍算在場，免得清單忽長忽短 */
export function unlockedLevels(data: RoomData): string[] {
  const present = data.seats.filter((s) => !s.left).map((s) => data.progress[s.pid]);
  return LEVELS.filter(
    (level) => isOpen(level, {}, {}) || present.some((p) => p && isOpen(level, p.stars, p.fails)),
  ).map((l) => l.id);
}

/** 沒有動畫在跑的階段：心跳很慢、不需要計時器 */
export const isIdle = ({ phase }: Pick<RoomData, 'phase'>): boolean =>
  phase === 'lobby' || phase === 'result';

/** 開局名單上的人：同一個座位與 ID，或清掉儲存空間後靠憑證坐回原位 */
export function starterOf(data: RoomData, seat: SeatData): boolean {
  return Boolean(
    data.run?.starters.some((s) => s.seat === seat.i && (s.pid === seat.pid || seat.prev?.pid === s.pid)),
  );
}

/** 這一局可以上場。大廳與結算時大家都算在場 */
export function inRun(data: RoomData, seat: SeatData): boolean {
  if (!data.run || isIdle(data)) return true;
  return !seat.late && starterOf(data, seat);
}

/** 廣播給所有人的樣子：不含 ID、密鑰、憑證 */
export function roomView(data: RoomData): RoomState {
  const view: RoomState = {
    code: data.code,
    phase: data.phase,
    level: data.level,
    seats: [...data.seats]
      .sort((a, b) => a.i - b.i)
      .map((seat) => ({
        i: seat.i,
        name: seat.name,
        look: seat.look,
        on: seat.on,
        ready: seat.ready,
        loaded: seat.loaded,
        ...(data.run && !isIdle(data) && !inRun(data, seat) ? { wait: true } : {}),
      })),
    host: hostOf(data),
    pause: data.pause,
    crew: data.run?.crew ?? data.seats.filter((s) => s.on).length,
    unlocked: unlockedLevels(data),
  };
  if (data.phase === 'countdown' && data.startAt !== null) view.startAt = data.startAt;
  if (data.phase === 'result' && data.result) view.result = data.result;
  return view;
}
