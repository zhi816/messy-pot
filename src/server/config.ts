import { NET } from '../shared/config.ts';

/** 大廳與結算畫面的心跳很慢，漏掉兩次再加一點緩衝才算沒聲音 */
const IDLE_SILENT_MS = 2 * NET.idlePingMs + 10_000;

/** 只有伺服器用的限制。客戶端也要知道的數字放 src/shared/config.ts。 */
export const SERVER = {
  /** 玩家在台灣：房間開在亞太，來回時間最短 */
  region: 'apac',

  // ───── 連線 ─────
  /** 連上後多久內要送 join */
  joinTimeoutMs: 10_000,
  /** 一個房間最多幾條連線（含還沒 join 的），避免被大量空連線占住 */
  maxSockets: 16,
  /** 遠超過正常大小的訊息直接斷線，不逐則警告 */
  hugeMessage: 16_384,
  /** 看不懂的訊息累積幾則就斷線 */
  badMessageLimit: 5,
  /** 因超速被丟掉的訊息累積幾則就斷線 */
  floodLimit: 150,
  /**
   * 多久沒收到任何訊息就當作離線（off）、就關掉這條殭屍連線（drop）。
   * 遊戲中客戶端每 NET.pingMs 送一次心跳，大廳與結算畫面每 NET.idlePingMs 一次。
   */
  silence: {
    busy: { off: 10_000, drop: 30_000 },
    idle: { off: IDLE_SILENT_MS, drop: IDLE_SILENT_MS },
  },
  /** 每個座位多久可以送一個表情 */
  emoteMs: 1000,
  /** 大廳換造型寫入合併間隔，避免連點狂寫儲存 */
  lookSaveMs: 1000,

  // ───── 遊戲迴圈 ─────
  /** 計時器一次最多補幾個 tick；落後太多就重新對時，不追 */
  maxCatchUpTicks: 5,
  maxLagMs: 1000,
  /** 遊戲中每幾個 tick 存一次檔（約 5 秒） */
  saveEveryTicks: 100,

  // ───── 資料庫 ─────
  /** 進房時等資料庫多久；超過就先讓人進來玩 */
  dbTimeoutMs: 3000,
  /** 查詢失敗後，隔多久才再試 */
  dbRetryMs: 15_000,
  /** 紀錄寫入失敗的重試間隔；用完後停在最後一個 */
  saveRetryMs: [2000, 5000, 15_000, 60_000, 300_000, 1_800_000],
  /** 一直寫不進去，多久後放棄 */
  saveGiveUpMs: 7 * 24 * 3_600_000,
  /** runs 防重複紀錄保留多久；要比 saveGiveUpMs 長 */
  runKeepMs: 30 * 24 * 3_600_000,

  // ───── API ─────
  /** 請求內容上限 */
  maxBodyBytes: 4096,
  /** 房號撞號時最多重抽幾次 */
  codeAttempts: 12,
  /** 猜錯太多次的來源，封鎖多久 */
  penaltyMs: 60_000,
} as const;
