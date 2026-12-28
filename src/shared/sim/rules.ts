import scoring from '../../../docs/design/scoring.v1.json' with { type: 'json' };
import { TICK_HZ } from '../config.ts';

/**
 * 玩法數值。計分、時間、難度全部讀 docs/design/scoring.v1.json（說明見 BENCHMARK.md §4–§6），
 * 這裡只換算成 tick；要調平衡請改那份 JSON，並把 rulesVersion 加一。
 */
const sec = (s: number) => Math.round(s * TICK_HZ);

/** JSON 裡以數字當鍵的表 → 依數字查詢；超出範圍取最接近的 */
function byNumber<T>(table: Record<string, T>): (n: number) => T {
  const keys = Object.keys(table)
    .map(Number)
    .sort((a, b) => a - b);
  const last = keys[keys.length - 1]!;
  return (n) => table[String(Math.min(Math.max(Math.round(n), keys[0]!), last))]!;
}

export type Mood = 'green' | 'yellow' | 'red';

const station = scoring.stationSec;
const named = scoring.namedCheckout;
const party = scoring.customerTypes.party;
const partyShare = byNumber(party.sizeByCrew);

export const RULES = {
  version: scoring.rulesVersion,
  /** true：走到砧板、水槽、火源旁就自動開始做；false：要按住按鈕（BENCHMARK §8 第 1 項） */
  autoWork: true,

  cutTicks: sec(station.chop),
  washTicks: sec(station.wash),
  douseTicks: sec(station.extinguish),
  cookTicks: sec(station.cook),
  /** 兩段烘烤（4-7／4-9）：空餅底預烤 5 秒、鋪料回爐 6 秒 */
  parbakeTicks: sec(5),
  rebakeTicks: sec(6),
  /** 飲料機：比較快，而且不會燒焦 */
  pourTicks: sec(4),
  /** 以下從「煮好」起算 */
  warnTicks: sec(station.warnAfterDone),
  burnTicks: sec(station.burnAfterDone),
  /** 從「燒焦」起算 */
  fireTicks: sec(station.fireAfterBurnt),
  /** 輸送帶每格多久 */
  beltTicks: sec(1),
  /** 櫃檯模式又要洗盤子的關卡：出餐後多久用過的容器回到水槽 */
  returnTicks: sec(5),

  /** 自己夾菜的店：等空盤幾秒（還要乘關卡的耐心倍數）、拿到盤子後想多久 */
  selfServe: {
    plateSec: scoring.selfServe.plateSec,
    thinkTicks: sec(scoring.selfServe.thinkSec),
  },

  /** 桌邊：吃多久、小費留在桌上多久 */
  eatTicks: sec(scoring.table.eatSec),
  tipStaysTicks: sec(scoring.table.tipStaysSec),

  pricePerIngredient: scoring.price.perIngredient,
  pricePerStep: scoring.price.perStep,
  roundTo: scoring.roundTo,
  /** 由高到低；剩餘耐心比例大於 patienceAbove 就用這一級 */
  tips: scoring.tip as { patienceAbove: number; color: Mood; rate: number }[],
  /** 邊界差這麼多以內，算較好的那一級（網路差的人不吃虧，BENCHMARK §5.2） */
  tipGraceTicks: sec(0.3),
  /** 「一起上」的單：第一道和最後一道差超過這麼久就沒有小費 */
  togetherTicks: sec(scoring.customerTypes.together.withinSec),
  /** 趕時間的客人：耐心乘上這個係數 */
  hurryFactor: scoring.customerTypes.hurry.patienceFactor,

  leavePenalty: scoring.penalty.customerLeft,
  burntPenalty: scoring.penalty.burnt,
  /** 同一個失誤（燒焦後客人等不到而離開）合計最多扣這麼多 */
  maxPenaltyPerMistake: scoring.penalty.maxPerMistake,
  scoreFloor: scoring.scoreFloor,

  /** 三顆星各佔滿分的比例；關卡檔有自己的星線時不用這個 */
  starRatio: byNumber(scoring.starRatio) as (crew: number) => readonly number[],
  power: byNumber(scoring.playerEfficiency),
  opening: byNumber(scoring.initialOrders),
  limit: byNumber(scoring.maxOrders),
  /** 場地裡第幾關 → 忙碌程度、耐心、長度 */
  stage: byNumber(scoring.stages),
  /** 場上訂單少於開場數這麼久，下一張就提早來 */
  refillTicks: sec(scoring.refillAfterSec),
  /** 剩下不到這麼久就不收新單（或這道菜的 W，取較長的） */
  lastOrderSec: scoring.lastOrderSec,
  rushTicks: sec(30),
  patience: scoring.patience,

  /** 指名結帳（BENCHMARK §4.5） */
  named: {
    fromIndex: named.fromLevelIndex,
    minConnected: named.minConnected,
    firstTicks: sec(named.firstSec),
    gapTicks: (index: number): number => sec(byNumber(named.gapSec)(index)),
    graceTicks: sec(named.graceSec),
    walkMargin: named.walkMargin,
    counterDelayTicks: sec(named.counterDelaySec),
    anyoneTicks: sec(named.anyoneAfterSec),
    shrinkTicks: sec(named.shrink.everySec),
    shrinkBy: named.shrink.amount,
    floorRatio: named.shrink.floorRatio,
  },

  /** 一批訂單（BENCHMARK §4.7）：一張單裡同樣的東西，這個人數玩時最多幾份 */
  batch: byNumber(scoring.customerTypes.batch.byCrew),

  /** 整桌客人一起到（BENCHMARK §4.6） */
  party: {
    holdTicks: sec(party.holdSec),
    warnTicks: sec(party.warnSec),
    dishKinds: party.dishKinds,
    patienceStep: byNumber(party.patienceStep),
    /** 這個人數玩時實際來幾位 */
    size: (full: number, crew: number): number =>
      Math.min(full, Math.max(party.minSize, Math.round(full * partyShare(crew)))),
    othersMax: byNumber(party.othersMax),
    doorGapTicks: sec(party.doorGapSec),
    giveUpTicks: sec(party.giveUpSec),
    lastEntryTicks: sec(party.lastEntrySec),
  },

  compensateTicks: sec(scoring.disconnect.compensateAfterSec),
  dropHeldTicks: sec(scoring.disconnect.dropHeldItemAfterSec),
  /** 有參加才記紀錄：結束時連著，或連線時間達到這個比例 */
  recordMinRatio: scoring.recordMinConnectedRatio,
  /** 同一關失敗幾次也解鎖下一關 */
  failsToUnlock: 2,
} as const;
