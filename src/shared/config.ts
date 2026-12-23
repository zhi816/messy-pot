import scoring from '../../docs/design/scoring.v1.json' with { type: 'json' };

/**
 * 全專案共用的技術常數。數字來自 docs/tech/NETWORK.md 的「初始目標」，實測後只改這裡。
 * 玩法數值（食譜、分數、時間）不放這裡，見 src/shared/levels 與 sim 的設定檔。
 */

/** 伺服器模擬頻率 */
export const TICK_HZ = 20;
export const TICK_MS = 1000 / TICK_HZ;

/** 座標量化：1 格 = 256 單位（格子整數＋0–255 格內偏移） */
export const Q = 256;

export const MOTION = {
  /** 角色走路速度（格／秒） */
  speed: 4.2,
  /** 角色碰撞半徑（格），決定抄近路時離桌角多遠 */
  radius: 0.3,
} as const;

export const NET = {
  protocolVersion: 1,
  /** 每幾個 tick 廣播一次差異（10 Hz） */
  snapshotEveryTicks: 2,
  /** 完整快照間隔 */
  fullSnapshotMs: 2000,
  /** 心跳間隔；連續遺失幾次視為斷線 */
  pingMs: 2000,
  /** 大廳與結算畫面的心跳間隔：沒有東西在動，拉長一點讓房間能休眠省用量 */
  idlePingMs: 20_000,
  missedPongs: 3,
  /** 沒有任何人連著時，暫停多久後結束這關（ADR-0008） */
  emptyPauseMs: scoring.disconnect.pauseWhenEmptyMaxSec * 1000,
  /** 有人按暫停後一直沒繼續，多久後結束這關回選關（房間一直醒著會吃掉免費用量） */
  userPauseMs: 10 * 60_000,
  /** 大廳滿員時，離線超過這段時間的座位可以讓給新朋友 */
  seatStealMs: 60_000,
  /** 沒有人連線多久後關閉房間 */
  roomIdleMs: 10 * 60_000,
  /** 切到背景多久才算離開（短暫看通知不觸發暫停） */
  awayGraceMs: 3000,
  /** 重連退避 */
  backoffMs: [500, 1000, 2000, 3000],
  backoffJitter: 0.3,
  /** 自己的位置差距小於此值時平滑拉回，否則直接跳 */
  snapCells: 0.5,
  smoothMs: 150,
  /** 伺服器願意把移動的起點往回推多久，抵銷上行延遲（見 docs/tech/NETWORK.md §4） */
  backdateMaxMs: 400,
  /** 別人角色的插值緩衝 */
  interpMs: 100,
  interpMaxMs: 300,
  /** 客戶端超過這段時間沒有確認快照，就暫停送差異，恢復後補完整快照 */
  staleClientMs: 5000,
  /** 單則訊息上限與每秒訊息上限（每條連線） */
  maxMessageBytes: 2048,
  maxMessagesPerSecond: 30,
  /** 連線燈號 */
  rttGoodMs: 150,
  rttOkMs: 400,
} as const;

export const ROOM = {
  /** 讀 docs/design/scoring.v1.json，日後可能到 6 */
  maxPlayers: scoring.maxPlayers,
  codeLength: 4,
  nameMaxLength: 12,
  /** 等所有人載完素材的上限 */
  loadTimeoutMs: 20_000,
  countdownMs: 3000,
  /** 暫停後繼續前的倒數 */
  resumeMs: 3000,
  /**
   * 有人斷線時怎麼辦（ADR-0008）。'continue'：還有人連著就照常進行；
   * 'wait'：任何人斷線就暫停等他（最多 NET.emptyPauseMs，其他人可以選擇不等）。
   */
  onDisconnect: 'continue' as 'continue' | 'wait',
} as const;
