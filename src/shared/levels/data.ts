import l11 from '../../../docs/levels/data/1-1.json' with { type: 'json' };
import l12 from '../../../docs/levels/data/1-2.json' with { type: 'json' };
import l13 from '../../../docs/levels/data/1-3.json' with { type: 'json' };
import l14 from '../../../docs/levels/data/1-4.json' with { type: 'json' };
import l15 from '../../../docs/levels/data/1-5.json' with { type: 'json' };
import l16 from '../../../docs/levels/data/1-6.json' with { type: 'json' };
import l21 from '../../../docs/levels/data/2-1.json' with { type: 'json' };
import l22 from '../../../docs/levels/data/2-2.json' with { type: 'json' };
import l23 from '../../../docs/levels/data/2-3.json' with { type: 'json' };
import l24 from '../../../docs/levels/data/2-4.json' with { type: 'json' };
import l25 from '../../../docs/levels/data/2-5.json' with { type: 'json' };
import l26 from '../../../docs/levels/data/2-6.json' with { type: 'json' };
import l31 from '../../../docs/levels/data/3-1.json' with { type: 'json' };
import l32 from '../../../docs/levels/data/3-2.json' with { type: 'json' };
import l33 from '../../../docs/levels/data/3-3.json' with { type: 'json' };
import l34 from '../../../docs/levels/data/3-4.json' with { type: 'json' };
import l35 from '../../../docs/levels/data/3-5.json' with { type: 'json' };
import l36 from '../../../docs/levels/data/3-6.json' with { type: 'json' };
import l41 from '../../../docs/levels/data/4-1.json' with { type: 'json' };
import l42 from '../../../docs/levels/data/4-2.json' with { type: 'json' };
import l43 from '../../../docs/levels/data/4-3.json' with { type: 'json' };
import l44 from '../../../docs/levels/data/4-4.json' with { type: 'json' };
import l45 from '../../../docs/levels/data/4-5.json' with { type: 'json' };
import l46 from '../../../docs/levels/data/4-6.json' with { type: 'json' };
import l51 from '../../../docs/levels/data/5-1.json' with { type: 'json' };
import l52 from '../../../docs/levels/data/5-2.json' with { type: 'json' };
import l53 from '../../../docs/levels/data/5-3.json' with { type: 'json' };
import l54 from '../../../docs/levels/data/5-4.json' with { type: 'json' };
import l55 from '../../../docs/levels/data/5-5.json' with { type: 'json' };
import l56 from '../../../docs/levels/data/5-6.json' with { type: 'json' };
import catalog from '../../../docs/levels/data/catalog.json' with { type: 'json' };
import { type Container, recipeOf } from '../recipes.ts';
import { RULES } from '../sim/rules.ts';
import type {
  BellDef,
  BuffetSlotDef,
  ChangeDef,
  CurbDef,
  FeastDef,
  FlowDef,
  LevelDef,
  LevelUi,
  PartyDef,
  RushDef,
  ScreenRect,
  SeatingDef,
  SimConfigDef,
  StockDef,
  TableDef,
  VenueDef,
  VenueId,
} from './types.ts';

/** docs/levels/data/*.json 的樣子（說明見 docs/levels/README.md §3） */
export interface RawLevel {
  id: string;
  ui?: LevelUi;
  venue: string;
  index: number;
  name: string;
  size: number[];
  grid: string[];
  crates: Record<string, string>;
  dispensers?: Record<string, string[]>;
  drinks?: Record<string, string>;
  buffet?: Record<string, BuffetSlotDef>;
  guestPlate?: boolean;
  container?: Container;
  spawns: number[][];
  service: string;
  features: { wash: boolean; fire: boolean };
  orderCycle: string[][];
  tutorial?: boolean;
  zones?: { name: string; cell: number[] }[];
  tables?: TableDef[];
  seating?: SeatingDef;
  stock?: StockDef;
  soloRelief?: boolean;
  sim?: SimConfigDef;
  bell?: BellDef;
  screens?: ScreenRect[];
  doors?: number[][];
  lane?: number[][];
  stand?: number[][];
  standFrom?: number[][];
  window?: number[][];
  flow?: FlowDef;
  curb?: CurbDef;
  feast?: FeastDef;
  rush?: RushDef[];
  change?: {
    atSec: number;
    warnSec?: number;
    orderCycle: string[][];
    buffet?: Record<string, BuffetSlotDef>;
    opens?: number[][];
    text?: string;
  };
  hurryEvery?: number;
  secondRoundEvery?: number;
  serveTogether?: boolean;
  party?: PartyDef[];
  loadAdjust?: Record<string, number>;
  patienceAdjust?: Record<string, number>;
  teaches: string;
  generated: {
    rulesVersion: number;
    levelSec: number;
    players: Record<string, { intervalSec: number; orders: number; fullScore: number; stars: number[] }>;
    workSec: Record<string, number>;
    patienceSec: Record<string, number>;
  };
}

export const RAW_LEVELS = [
  l41,
  l42,
  l43,
  l44,
  l45,
  l46,
  l51,
  l52,
  l53,
  l54,
  l55,
  l56,
  l11,
  l12,
  l13,
  l14,
  l15,
  l16,
  l21,
  l22,
  l23,
  l24,
  l25,
  l26,
  l31,
  l32,
  l33,
  l34,
  l35,
  l36,
] as unknown as readonly RawLevel[];

export const VENUES: readonly VenueDef[] = [...catalog.venues]
  .sort((a, b) => a.order - b.order)
  .map((v) => ({ id: v.id as VenueId, name: v.name, blurb: v.signature }));

/**
 * 這一關沒標成碗的容器是哪一種；只有飲料的單不影響。碗另外有記號（`k: 'bowl'`），
 * 所以碗和盤子都用的關卡要算盤子，不能看第一道菜，不然乾麵和空盤會畫成碗（問題 101）。全是碗的關卡才算碗。
 */
function containerOf(cycles: readonly (readonly string[])[]): Container {
  const used = cycles
    .flat()
    .map((r) => recipeOf(r).container)
    .filter((c) => c !== null);
  return used.find((c) => c !== 'bowl') ?? used[0] ?? 'plate';
}

type Spot = [number, number];

export function toLevel(raw: RawLevel): LevelDef {
  const { change, generated } = raw;
  const dispensers =
    raw.dispensers ??
    (raw.drinks
      ? Object.fromEntries(Object.entries(raw.drinks).map(([tile, id]) => [tile, [id]]))
      : undefined);
  return {
    id: raw.id,
    venue: raw.venue as VenueId,
    index: raw.index,
    name: raw.name,
    blurb: raw.teaches,
    seconds: raw.sim?.levelSec ?? RULES.stage(raw.index).levelSec,
    map: raw.grid,
    crates: raw.crates,
    spawns: raw.spawns as Spot[],
    service: raw.service === 'table' ? 'table' : raw.service === 'buffet' ? 'buffet' : 'counter',
    container: raw.container ?? containerOf([...raw.orderCycle, ...(change?.orderCycle ?? [])]),
    ...(dispensers ? { dispensers } : {}),
    ...(raw.buffet ? { buffet: raw.buffet } : {}),
    ...(raw.guestPlate ? { guestPlate: true } : {}),
    ...(raw.seating ? { seating: raw.seating } : {}),
    ...(raw.stock ? { stock: raw.stock } : {}),
    ...(raw.soloRelief ? { soloRelief: true } : {}),
    ...(raw.sim ? { sim: raw.sim } : {}),
    ...(raw.bell ? { bell: raw.bell } : {}),
    cycle: raw.orderCycle,
    work: generated.workSec,
    stars: Object.fromEntries(Object.entries(generated.players).map(([n, p]) => [n, p.stars])),
    teach: raw.tutorial === true,
    wash: raw.features.wash,
    fire: raw.features.fire,
    ...(raw.rush ? { rush: raw.rush } : {}),
    ...(change ? { change: change as ChangeDef } : {}),
    ...(raw.hurryEvery ? { hurryEvery: raw.hurryEvery } : {}),
    ...(raw.secondRoundEvery ? { secondRoundEvery: raw.secondRoundEvery } : {}),
    ...(raw.serveTogether ? { serveTogether: true } : {}),
    ...(raw.party ? { party: raw.party } : {}),
    ...(raw.loadAdjust ? { loadAdjust: raw.loadAdjust } : {}),
    ...(raw.patienceAdjust ? { patienceAdjust: raw.patienceAdjust } : {}),
    ...(raw.zones ? { zones: raw.zones as { name: string; cell: Spot }[] } : {}),
    ...(raw.tables ? { tables: raw.tables } : {}),
    ...(raw.screens ? { screens: raw.screens } : {}),
    ...(raw.doors ? { doors: raw.doors as Spot[] } : {}),
    ...(raw.lane ? { lane: raw.lane as Spot[] } : {}),
    ...(raw.stand ? { stand: raw.stand as Spot[] } : {}),
    ...(raw.standFrom ? { standFrom: raw.standFrom as Spot[] } : {}),
    ...(raw.window ? { window: raw.window as Spot[] } : {}),
    ...(raw.flow ? { flow: raw.flow } : {}),
    ...(raw.curb ? { curb: raw.curb } : {}),
    ...(raw.feast ? { feast: raw.feast } : {}),
    ...(raw.ui ? { ui: raw.ui } : {}),
  };
}
