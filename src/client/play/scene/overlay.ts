import type { Json } from '../../../shared/entities.ts';
import type { LevelDef, LevelMap, ScreenRect, Station } from '../../../shared/levels/types.ts';
import type { Look } from '../../../shared/look.ts';
import { recipeOf } from '../../../shared/recipes.ts';
import { cookTicks, heatState, workDone } from '../../../shared/sim/cooking.ts';
import { besideTable } from '../../../shared/sim/escort.ts';
import type { BellWire, ChefWire, Process, StationWire } from '../../../shared/sim/types.ts';
import {
  areaOf,
  aroundOf,
  headOf,
  type Plan,
  planBubbles,
  restockTagBox,
  SIGN,
  type Sight,
  sceneryOf,
  stockBadgeBox,
  type TagPoint,
} from '../model/bubble-plan.ts';
import {
  type Box,
  BUBBLE,
  bubbleTailLength,
  cover,
  faceOf,
  framed,
  hudBoxes,
  orderWidth,
  type Placed,
  payWidth,
  placeBubbles,
  placeOne,
  waitingBox,
  within,
} from '../model/bubbles.ts';
import { coachSlot } from '../model/coach.ts';
import { openingGuestWalkTicks, walkingIn } from '../model/guests.ts';
import { alertPlaces, clearOfHud, payStripPlace, type StripAvoid } from '../model/hints.ts';
import { bellBarBox } from '../model/hold.ts';
import {
  type CallView,
  callView,
  EMOTES,
  moodOf,
  type OrderView,
  orderViews,
  showsCoach,
} from '../model/hud.ts';
import type { Mark } from '../model/lessons.ts';
import { seatColor } from '../model/looks.ts';
import { type PartySignView, type PartySpotCache, partySignViews } from '../model/party.ts';
import { COIN, facePic, stockPic, warePic } from '../model/pictures.ts';
import type { OffScreenAlert, ScreenEdge } from '../model/screens.ts';
import {
  type HostBadgeLayout,
  hitHostGroupBox,
  hostGroupsOf,
  layoutHostBadges,
  stockPairColor,
  tableSeatInfos,
  tableWorldRect,
} from '../model/seating.ts';
import { type Place, placeId, shifted, wholeMap } from '../model/seats.ts';
import { boardTops, bodyBox, leaderOf, placeHeld, placeShouts, placeTags, SHOUT_H } from '../model/tags.ts';
import { windowSigns } from '../model/takeaway.ts';
import {
  cellPixels,
  type Insets,
  type Point,
  project,
  TILE,
  TOP,
  type View,
  worldX,
  worldZ,
} from '../model/view.ts';
import type { Walker } from '../model/walkers.ts';
import { badgeHeight } from './kitchen.ts';

/**
 * 疊在 3D 上面的 2D 畫布：進度環、客人的泡泡、名牌、飄字。
 * 用畫布而不是幾十個 DOM 元素，手機上每個畫格重畫才夠快。
 * 狀態一律同時用形狀（勾、驚嘆號、火）和顏色表示，不只靠顏色。
 */

/** 顏色和字型都讀介面的變數（theme.css），換配色時畫布跟著換 */
let INK = '';
let CREAM = '';
let WATER = '';
let HEAT = '';
let PAPER = '';
let DIM = '';
let FONT = '';
const MOOD = { green: '', yellow: '', red: '' };
function readTheme(): void {
  const css = getComputedStyle(document.documentElement);
  const pick = (name: string): string => css.getPropertyValue(name).trim();
  INK = pick('--ink');
  CREAM = pick('--enamel');
  WATER = pick('--mist-deep');
  HEAT = pick('--yolk');
  PAPER = pick('--pay');
  DIM = pick('--cream-edge');
  FONT = pick('--font');
  Object.assign(MOOD, { green: pick('--scallion'), yellow: pick('--soon'), red: pick('--tomato') });
}
/** 座位顏色加深，白字放在上面、或當字的顏色才看得清楚 */
const deep = (hex: string): string => {
  const part = (at: number, dark: number) =>
    Math.round(Number.parseInt(hex.slice(at, at + 2), 16) * 0.78 + dark * 0.22);
  return `rgb(${part(1, 27)} ${part(3, 18)} ${part(5, 10)})`;
};
/** 廚房裡名牌最寬多少：約兩格，走近時才不會疊成一團 */
const KITCHEN_NAME = 88;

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
interface Float {
  text: string;
  good: boolean;
  x: number;
  y: number;
  z: number;
  age: number;
}

type PromptIcon = 'down' | 'ring' | 'cross';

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
const topNotes = ({ waits, u, safe }: OverlayFrame, width: number): Box[] =>
  waits ? [waitingBox(width, u, safe)] : [];

/** 教學提示的框（model/coach.ts 挑的，本來就避開客人的泡泡）：名牌和喊話也讓開 */
const coachNotes = ({ waits, level, u, safe }: OverlayFrame, { width, height }: View): Box[] =>
  !waits && showsCoach(level) ? [coachSlot(level, width, height, u, safe)] : [];

/** 教學框選的顏色 */
const MARK = '#ffd34d';

/** 剛送到的菜保留綠勾幾秒後再從泡泡移出（問題 67） */
const DONE_FLASH_SEC = 0.6;

/** 一張單的泡泡多寬（還沒乘介面倍率）；沒有任何要畫的菜時回 0 */
const bubbleWidth = (o: OrderView, dishes: OrderView['dishes'] = o.dishes): number => {
  if (o.asking) return BUBBLE.ask;
  if (o.waiting) return orderWidth(1);
  if (dishes.length === 0) return 0;
  return orderWidth(dishes.reduce((n, d) => n + (d.more === undefined ? 1 : 2), 0));
};

/** 叫人結帳的泡泡在名單裡的代號，其他的是單號 */
const PAYER = 'pay';
type Head = Point & { chin: number };
const NO_PLAN: Plan = { places: new Map(), orders: new Map(), pays: new Map(), spares: new Map() };

/** 檯面上那一疊、水槽裡洗好還沒拿走的，有幾個乾淨的 */
const cleanOn = (s: Station, wire: StationWire): number =>
  s.kind === 'sink' ? (wire.n ?? 0) : wire.i?.t === 'plate' ? (wire.i.n ?? 0) : 0;

/** 小圖：名字見 model/pictures.ts */
export type Icons = ReadonlyMap<string, HTMLImageElement>;

export class Overlay {
  private readonly c: CanvasRenderingContext2D;
  private floats: Float[] = [];
  private readonly bubbles = new Map<number, { id: number; left: number }>();
  private readonly shorts = new Map<string, string>();
  /** 每個位置的泡泡放哪裡，和它是替哪一關、哪個畫面大小算的 */
  private plan: Plan = NO_PLAN;
  private key = '';
  private planned: View | null = null;
  /** 現在有哪些泡泡 */
  private readonly now = new Map<string, { head: Head; box: Placed }>();
  /** 「客人叫你收錢」那一條；叫到自己時才有 */
  private strip: Box | null = null;
  /** 另一區邊緣提示的點擊熱區（最少 44×44 px） */
  private alertBoxes: Box[] = [];
  /** 候位客人人數牌與互不重疊的點擊熱區 */
  private seatPrompts: { tid: number; box: Box }[] = [];
  /** 畫出來的帶位提示（含「先收碗盤」「坐不下」）：名牌、手持物和喊話讓開 */
  private promptBoxes: Box[] = [];
  private hostBadges: HostBadgeLayout[] = [];
  /** 大桌預告牌子與快取位置（跟著 arrange 的 key 重算） */
  private partySigns: readonly PartySignView[] = [];
  private readonly partySpots: PartySpotCache = new Map();
  /** 泡泡出現多久了：剛出現時彈一下 */
  private readonly ages = new Map<string, number>();
  private readonly spots = new Map<number, number>();
  /** 站著等菜的客人，泡泡放哪裡（人沒動、也沒被擋到就不換位置） */
  private readonly strolls = new Map<string, { at: string; box: Placed }>();
  /** 客人走開的座位上，還沒送到的飲料：提醒要放哪一桌 */
  private drinks: { box: Box; dish: string }[] = [];
  private readonly shoutSpots = new Map<number, number>();
  private readonly heldSpots = new Map<number, number>();
  /** 每張單上一格各道菜是否已送到（重連／中途加入已送到的不閃綠勾，問題 67） */
  private readonly dishSeen = new Map<string, boolean[]>();
  /** 剛送到的菜綠勾留到哪個時間點（單號:格號 → this.t 秒數） */
  private readonly dishFlash = new Map<string, number>();
  private t = 0;
  private step = 0;
  icons: Icons = new Map();

  constructor(private readonly canvas: HTMLCanvasElement) {
    readTheme();
    this.c = canvas.getContext('2d')!;
    // 字型晚一點才載好：量過的寬度要重算
    document.fonts?.addEventListener('loadingdone', () => this.shorts.clear());
  }

  float(text: string, good: boolean, x: number, y: number, z: number): void {
    // 同一個地方連續發生時往上錯開，不要疊在一起
    const crowd = this.floats.filter((f) => f.age < 0.5 && f.x === x && f.z === z).length;
    this.floats.push({ text, good, x, y: y + crowd * 0.2, z, age: 0 });
  }
  emote(seat: number, id: number): void {
    this.bubbles.set(seat, { id, left: 2.6 });
    this.shoutSpots.delete(seat);
  }
  /** 點在畫布上的座標是否落在邊緣提示上 */
  hitAlert(at: Point): boolean {
    return this.alertBoxes.some((b) => at.x >= b.x && at.x <= b.x + b.w && at.y >= b.y && at.y <= b.y + b.h);
  }
  /** 點在哪一張單（或結帳）的泡泡上 */
  hitBubble(at: Point): string | null {
    for (const [key, { box }] of this.now) {
      if (at.x >= box.x && at.x <= box.x + box.w && at.y >= box.y && at.y <= box.y + box.h) return key;
    }
    return null;
  }
  /** 點在「帶到這裡」上的話，是哪一張桌子 */
  hitSeatPrompt(at: Point): number | null {
    const hit = this.seatPrompts.find(
      ({ box: b }) => at.x >= b.x && at.x <= b.x + b.w && at.y >= b.y && at.y <= b.y + b.h,
    );
    return hit?.tid ?? null;
  }
  /** 點在畫布上的座標是否落在候位客人（或頭上人數牌）上 */
  hitHostGroup(at: Point): number | null {
    return hitHostGroupBox(this.hostBadges, at);
  }
  clear(): void {
    this.floats = [];
    this.bubbles.clear();
    this.ages.clear();
    this.spots.clear();
    this.heldSpots.clear();
    this.strolls.clear();
    this.drinks = [];
    this.shoutSpots.clear();
    this.dishSeen.clear();
    this.dishFlash.clear();
    this.now.clear();
    this.plan = NO_PLAN;
    this.key = '';
    this.strip = null;
    this.alertBoxes = [];
    this.hostBadges = [];
    this.seatPrompts = [];
    this.promptBoxes = [];
    this.partySigns = [];
    this.partySpots.clear();
    this.c.setTransform(1, 0, 0, 1, 0, 0);
    this.c.clearRect(0, 0, this.canvas.width, this.canvas.height);
  }

  draw(f: OverlayFrame): void {
    this.begin(f.view, f.dt);
    this.alertBoxes = [];
    this.hostBadges = [];
    this.seatPrompts = [];
    this.promptBoxes = [];
    const { w, h } = f.map.grid;
    const rect = f.rect ?? wholeMap(f.map);
    const [ox, oy, rw, rh] = rect;
    const inRect = (x: number, y: number, margin = 0) =>
      x >= ox - margin && x <= ox + rw - 1 + margin && y >= oy - margin && y <= oy + rh - 1 + margin;
    const cell = cellPixels(f.view);

    // 帶位選桌高亮畫在桌面層、泡泡與名牌之下
    if (f.level.seating?.mode === 'player') this.drawSeatTables(f, rect);

    for (const s of f.map.stations) {
      if (!inRect(s.x, s.y)) continue;
      const wire = f.entities.get(s.id) as StationWire | undefined;
      if (wire) this.station(s, wire, f.tick, this.badgeAt(f, s), f.u, cell, f);
    }
    this.drawMarks(f, rect);
    this.drawWindows(f, rect);
    // 剛開工的客人還在走進來，坐好了泡泡才出來
    const orders = orderViews(f.entities, f.tick).filter(
      (o) =>
        !walkingIn(
          { b: o.born },
          f.tick,
          openingGuestWalkTicks(f.level, f.map, o.table ?? undefined, o.stand),
        ),
    );
    const call = callView(f.entities, f.tick);
    const visible = this.visibleDishes(orders);
    this.arrange(f, orders, visible, call, rect);
    this.partySigns = partySignViews(
      { level: f.level, map: f.map, view: f.localView ?? f.view, u: f.u, safe: f.safe, rect, tall: f.tall },
      f.entities,
      f.tick,
      this.plan,
      this.partySpots,
    );
    if (call?.seat === f.me && this.now.has(PAYER)) this.arrow(f);
    const visiblePeople = f.people.filter((p) =>
      inRect(p.x / TILE + (w - 1) / 2, p.z / TILE + (h - 1) / 2, 0.6),
    );
    const filteredFrame = { ...f, people: visiblePeople };
    const tags = this.tags(filteredFrame);
    for (const sign of this.partySigns) {
      const { box } = sign;
      this.capsule(box.x + box.w / 2, box.y + box.h / 2, box.w, box.h, sign.clear ? HEAT : CREAM, INK);
      this.text(sign.text, box.x + box.w / 2, box.y + box.h / 2 + 0.5 * f.u, sign.fontSize, INK);
    }
    // 離客人遠的先畫，拉長的尖角才不會壓在別人的泡泡上
    const reach = (o: OrderView): number => {
      const at = this.now.get(o.key);
      return at ? Math.hypot(at.box.x + at.box.w / 2 - at.head.x, at.box.y - at.head.y) : 0;
    };
    for (const d of this.drinks) this.drinkChip(d.box, d.dish, f.u);
    const ware = warePic(f.level.container ?? 'plate');
    for (const o of [...orders].sort((a, b) => reach(b) - reach(a)))
      this.bubble(
        f,
        o.key,
        o.mood,
        (box) => this.order(box, o, visible.get(o.key) ?? o.dishes, f.u, ware),
        o.left < 0.2,
      );
    if (call) this.bubble(f, PAYER, 'pay', (box) => this.pay(box, call, f), false);
    for (const id of this.ages.keys()) if (!this.now.has(id)) this.ages.delete(id);
    if (this.strip) this.called(this.strip, f);
    if (f.level.seating?.mode === 'player') this.drawHostBadges(f, rect);
    if (f.alerts && f.alerts.length > 0) this.drawAlerts(f, f.alerts);
    const held = this.held(filteredFrame, tags);
    this.shouts(filteredFrame, [...tags, ...held]);
    this.drawStockPills(f, rect);
    this.drawBellOverlays(f, rect);
    this.rise(f);
  }

  /** 帶位關卡：桌子人數標示，以及選取候位客後的可坐／剛好坐滿／髒桌／不能坐高亮 */
  private drawSeatTables(f: OverlayFrame, rect: ScreenRect): void {
    const [ox, oy, rw, rh] = rect;
    // 只有自己帶著客人走時才高亮，而且只高亮走近的桌子（問題 85）
    const mine = hostGroupsOf(f.entities, f.level, f.tick, f.map, f.chefs).find((g) => g.by === f.me);
    const chef = f.chefs?.find((p) => p.seat === f.me);
    const selected = mine?.spots && chef ? mine : null;
    const infos = tableSeatInfos(f.level, f.map, f.entities, selected?.sz ?? null);
    this.seatPrompts = [];
    const { c, u } = { c: this.c, u: f.u };
    const pulse = 0.5 + 0.5 * Math.sin(this.t * 8);

    for (const info of infos) {
      const [tx, ty] = info.def.at;
      const [tw, th] = info.def.size;
      if (tx + tw - 1 < ox || tx > ox + rw - 1 || ty + th - 1 < oy || ty > oy + rh - 1) continue;
      const near = selected !== null && besideTable(f.map, chef!.x, chef!.y, info.tid);
      if (!near) info.highlight = null;
      // 辦桌客只能坐辦桌那張大桌
      else if (selected!.feast && info.tid !== f.level.feast?.table) info.highlight = 'dim';
      const wr = tableWorldRect(f.map, info.def);
      const corners = [
        project(f.view, wr.minX, 0.415, wr.minZ),
        project(f.view, wr.maxX, 0.415, wr.minZ),
        project(f.view, wr.maxX, 0.415, wr.maxZ),
        project(f.view, wr.minX, 0.415, wr.maxZ),
      ];
      const trace = () => {
        c.beginPath();
        c.moveTo(corners[0]!.x, corners[0]!.y);
        for (let i = 1; i < 4; i++) c.lineTo(corners[i]!.x, corners[i]!.y);
        c.closePath();
      };
      const midX = (corners[0]!.x + corners[2]!.x) / 2;
      const midY = (corners[0]!.y + corners[2]!.y) / 2;
      const frontY = (corners[2]!.y + corners[3]!.y) / 2;

      if (info.highlight === 'dim') {
        c.save();
        trace();
        c.fillStyle = 'rgba(34, 24, 16, 0.46)';
        c.fill();
        c.lineWidth = 2 * u;
        c.strokeStyle = 'rgba(34, 24, 16, 0.35)';
        c.stroke();
        c.restore();
      } else if (info.highlight === 'dirty') {
        c.save();
        trace();
        c.fillStyle = 'rgba(240, 140, 43, 0.24)';
        c.fill();
        c.lineWidth = 3.5 * u;
        c.strokeStyle = '#f08c2b';
        c.stroke();
        c.restore();
      } else if (info.highlight === 'fit') {
        c.save();
        trace();
        c.fillStyle = 'rgba(73, 178, 76, 0.22)';
        c.fill();
        c.lineWidth = 3.5 * u;
        c.strokeStyle = '#38a349';
        c.stroke();
        c.restore();
      } else if (info.highlight === 'exact') {
        c.save();
        trace();
        c.fillStyle = `rgba(116, 255, 110, ${0.26 + pulse * 0.14})`;
        c.fill();
        c.shadowColor = '#7eff6a';
        c.shadowBlur = (8 + pulse * 6) * u;
        c.lineWidth = 5 * u;
        c.strokeStyle = '#7eff6a';
        c.stroke();
        c.shadowBlur = 0;
        c.lineWidth = 2.5 * u;
        c.strokeStyle = '#1f7a30';
        c.stroke();
        c.restore();
      }

      if (info.highlight === null && info.status === 'busy') continue;
      // 桌型人數小標（平常只標在空桌／髒桌桌面中央，不擋住坐著的客人或廚師名牌；選取時加強提示）
      const tagColor =
        info.highlight === 'exact'
          ? '#1f7a30'
          : info.highlight === 'fit'
            ? '#38a349'
            : info.highlight === 'dirty'
              ? '#c76810'
              : info.highlight === 'dim'
                ? '#5c4b3c'
                : INK;
      const tagFill =
        info.highlight === 'exact'
          ? '#e9ffe4'
          : info.highlight === 'dirty'
            ? '#fff1de'
            : info.highlight === 'dim'
              ? '#d4cabd'
              : CREAM;
      // 走近才出現的提示：圖示加短字，不只靠顏色
      const prompt: readonly [PromptIcon, string] | null =
        info.highlight === 'exact'
          ? ['down', '帶到這裡・剛好']
          : info.highlight === 'fit'
            ? ['down', '帶到這裡']
            : info.highlight === 'dirty'
              ? ['ring', '先收碗盤']
              : info.highlight === 'dim' && info.status !== 'busy'
                ? ['cross', '坐不下']
                : null;
      const size = (prompt ? 11 : info.highlight ? 10.5 : 11) * u;
      const label = prompt?.[1] ?? `${info.seats}`;
      this.c.font = `900 ${size}px ${FONT}`;
      const icon = prompt ? 13 * u : 0;
      const bw = prompt ? this.c.measureText(label).width + icon + 14 * u : 18 * u;
      const bh = (prompt ? 22 : 16) * u;
      const by = Math.min(
        f.view.height - 56 * u,
        Math.max(f.safe.top + 12 * u, info.highlight ? midY : (midY + frontY) / 2),
      );
      c.save();
      c.globalAlpha = info.highlight === 'dim' ? 0.72 : 1;
      this.capsule(midX, by, bw, bh, tagFill, tagColor);
      this.text(label, midX + icon / 2, by + 0.5 * u, size, tagColor);
      const box = { x: midX - bw / 2, y: by - bh / 2, w: bw, h: bh };
      if (prompt) {
        this.promptIcon(prompt[0], box.x + 7 * u + icon / 2 - 2 * u, by, 4 * u, tagColor);
        this.promptBoxes.push(box);
      }
      if (info.highlight === 'exact' || info.highlight === 'fit') {
        this.seatPrompts.push({ tid: info.tid, box });
      }
      c.restore();
    }
  }

  /** 帶位提示前面的小圖：往下的箭頭（坐這裡）、圓圈（先收）、叉（不行） */
  private promptIcon(kind: PromptIcon, x: number, y: number, r: number, color: string) {
    const { c } = this;
    c.save();
    c.beginPath();
    if (kind === 'down') {
      c.moveTo(x - r, y - r * 0.7);
      c.lineTo(x + r, y - r * 0.7);
      c.lineTo(x, y + r * 0.9);
      c.closePath();
      c.fillStyle = color;
      c.fill();
    } else {
      if (kind === 'ring') c.arc(x, y, r * 0.85, 0, Math.PI * 2);
      else {
        c.moveTo(x - r * 0.8, y - r * 0.8);
        c.lineTo(x + r * 0.8, y + r * 0.8);
        c.moveTo(x + r * 0.8, y - r * 0.8);
        c.lineTo(x - r * 0.8, y + r * 0.8);
      }
      c.lineWidth = r * 0.5;
      c.strokeStyle = color;
      c.stroke();
    }
    c.restore();
  }

  /** 候位區每位組長頭上的人數與耐心牌（點擊可選取／取消） */
  private drawHostBadges(f: OverlayFrame, rect: ScreenRect): void {
    const [ox, oy, rw, rh] = rect;
    const groups = hostGroupsOf(f.entities, f.level, f.tick, f.map, f.chefs).filter((g) => {
      const [x, y] = [Math.round(g.x), Math.round(g.y)];
      return x >= ox && x <= ox + rw - 1 && y >= oy && y <= oy + rh - 1;
    });
    const { c, u } = { c: this.c, u: f.u };
    const mine = groups.find((g) => g.by === f.me);
    const laid = layoutHostBadges(groups, f.view, f.map, u, f.safe, mine?.gid ?? null);
    this.hostBadges = laid;
    for (const item of laid) {
      const { badgeBox: b, selected, scale, mood, left, sz } = item;
      const bx = b.x + b.w / 2;
      const by = b.y + b.h / 2;
      const bw = b.w;
      c.save();
      if (selected) {
        c.shadowColor = '#f4b63f';
        c.shadowBlur = 9 * u;
      }
      this.capsule(bx, by, bw, b.h, selected ? '#fff6d8' : CREAM, selected ? MOOD.green : MOOD[mood]);
      c.shadowBlur = 0;
      // 小箭頭指向候位組客人（跟著走的組牌子就在頭上或腳下，不用箭頭）
      if (!item.following) {
        c.beginPath();
        c.moveTo(bx + bw / 2 - 1, by - 4 * u);
        c.lineTo(bx + bw / 2 + 6 * u, by);
        c.lineTo(bx + bw / 2 - 1, by + 4 * u);
        c.closePath();
        c.fillStyle = selected ? MOOD.green : MOOD[mood];
        c.fill();
      }
      const host = item.leader;
      if (host === undefined) {
        this.patience(bx - bw * 0.26, by, 6.6 * u * scale, left, MOOD[mood]);
        this.text(`${sz}人`, bx + bw * 0.16, by + 0.5 * u, 11 * u * scale, INK);
      } else {
        // 誰在帶哪一組：自己的可以點掉（✕），別人的寫名字、用他的顏色
        this.patience(bx - bw * 0.34, by, 6.6 * u * scale, left, MOOD[mood]);
        const name = f.people.find((p) => p.seat === host)?.name ?? `${host + 1}P`;
        const label = host === f.me ? `${sz}人 ✕` : `${sz}人 ${this.short(name, 10 * u, 24 * u)}`;
        const color = host === f.me ? INK : deep(seatColor(host));
        this.text(label, bx + bw * 0.14, by + 0.5 * u, 10 * u * scale, color);
      }
      c.restore();
    }
  }

  /** 大廳：只有名牌和表情。apart：兩個人站多開（公尺） */
  drawLineUp(view: View, people: readonly Person[], me: number, dt: number, apart: number): void {
    this.begin(view, dt);
    const gap = project(view, apart, 1.14, 0).x - project(view, 0, 1.14, 0).x;
    this.names(
      view,
      people,
      me,
      people.length > 1 ? gap - 8 : view.width / 2,
      people.length > 1 ? 0.86 : 1.08,
    );
  }

  /** 太長的名字後面變成「…」。每個畫格都會問，所以記住算過的 */
  private short(name: string, size: number, max: number): string {
    const key = `${size}|${Math.round(max)}|${name}`;
    const known = this.shorts.get(key);
    if (known !== undefined) return known;
    this.c.font = `900 ${size}px ${FONT}`;
    const chars = [...name];
    let n = chars.length;
    const text = () => (n < chars.length ? `${chars.slice(0, n).join('')}…` : name);
    while (n > 1 && this.c.measureText(text()).width > max) n--;
    if (this.shorts.size > 60) this.shorts.clear();
    this.shorts.set(key, text());
    return text();
  }

  private begin(v: View, dt: number): void {
    this.t += dt;
    this.step = dt;
    const dpr = Math.min(2.5, window.devicePixelRatio || 1);
    const [w, h] = [Math.round(v.width * dpr), Math.round(v.height * dpr)];
    if (this.canvas.width !== w || this.canvas.height !== h) {
      this.canvas.width = w;
      this.canvas.height = h;
    }
    this.c.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.c.clearRect(0, 0, v.width, v.height);
    this.c.lineCap = this.c.lineJoin = 'round';
    this.c.textAlign = 'center';
    this.c.textBaseline = 'middle';
  }

  // ───────── 小零件 ─────────
  private dot(at: Point, r: number, fill: string, edge = INK): void {
    const { c } = this;
    c.beginPath();
    c.arc(at.x, at.y, r, 0, Math.PI * 2);
    c.fillStyle = fill;
    c.fill();
    c.lineWidth = 2;
    c.strokeStyle = edge;
    c.stroke();
  }
  /** 從 12 點鐘方向順時針填滿的圓環 */
  private pie(at: Point, r: number, part: number, color: string): void {
    const { c } = this;
    c.beginPath();
    c.arc(at.x, at.y, r, 0, Math.PI * 2);
    c.lineWidth = 5;
    c.strokeStyle = 'rgba(255,253,247,.92)';
    c.stroke();
    if (part <= 0) return;
    c.beginPath();
    c.arc(at.x, at.y, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * Math.min(1, part));
    c.strokeStyle = color;
    c.lineWidth = 4;
    c.stroke();
  }
  private capsule(
    x: number,
    y: number,
    w: number,
    h: number,
    fill: string,
    edge: string,
    tail?: number,
    tipX = x,
  ): void {
    const { c } = this;
    const r = Math.min(h / 2, 12);
    c.beginPath();
    c.roundRect(x - w / 2, y - h / 2, w, h, r);
    if (tail) {
      const tx = Math.min(x + w / 2 - 8, Math.max(x - w / 2 + 8, tipX));
      c.moveTo(tx - 5, y + h / 2 - 1);
      c.lineTo(tipX, y + h / 2 + tail);
      c.lineTo(tx + 5, y + h / 2 - 1);
    }
    c.lineWidth = 3;
    c.strokeStyle = edge;
    c.stroke();
    c.fillStyle = fill;
    c.fill();
  }
  private text(s: string, x: number, y: number, size: number, fill: string, edge?: string): void {
    const { c } = this;
    c.font = `900 ${size}px ${FONT}`;
    if (edge) {
      c.lineWidth = Math.max(3, size * 0.24);
      c.strokeStyle = edge;
      c.strokeText(s, x, y);
    }
    c.fillStyle = fill;
    c.fillText(s, x, y);
  }
  /** 小圖放進 w×h 的框裡，中心在 (x, y)，不變形 */
  private picture(key: string, x: number, y: number, w: number, h: number): void {
    const icon = this.icons.get(key);
    if (!icon?.complete || icon.naturalWidth === 0) return;
    const s = Math.min(w / icon.naturalWidth, h / icon.naturalHeight);
    const [iw, ih] = [icon.naturalWidth * s, icon.naturalHeight * s];
    this.c.drawImage(icon, x - iw / 2, y - ih / 2, iw, ih);
  }
  private tickMark(at: Point, size: number): void {
    const { c } = this;
    c.beginPath();
    c.moveTo(at.x - size, at.y);
    c.lineTo(at.x - size * 0.25, at.y + size * 0.7);
    c.lineTo(at.x + size, at.y - size * 0.7);
    c.strokeStyle = CREAM;
    c.lineWidth = 3.5;
    c.stroke();
  }

  // ───────── 工作站 ─────────
  /** 自助餐數量牌的框：往廚房側挪，不蓋菜盤（問題 45，model/bubble-plan.ts 算） */
  private stockBox(f: OverlayFrame, s: Station): Box {
    const { w, h } = f.map.grid;
    return stockBadgeBox(f.view, f.map, s, f.u, [worldX(w, s.x), worldZ(h, s.y)]);
  }
  /** 火候、進度畫在哪裡：東西正上方，被分數擋到就讓開。數量牌回傳牌子中心 */
  private badgeAt(f: OverlayFrame, s: Station): Point {
    if (s.kind === 'buffet') {
      const box = this.stockBox(f, s);
      return { x: box.x + box.w / 2, y: box.y + box.h / 2 };
    }
    const { w, h } = f.map.grid;
    return clearOfHud(project(f.view, worldX(w, s.x), badgeHeight(s), worldZ(h, s.y)), f);
  }

  /** 正在顯示存量牌的工作站（R 冷藏櫃、有存量的 L 飲料機）位置 */
  private stockPillAt(f: OverlayFrame, s: Station): Point {
    const { w, h } = f.map.grid;
    const p = project(f.view, worldX(w, s.x), 0.28, worldZ(h, s.y) + TILE * 0.42);
    return clearOfHud(p, f);
  }

  /** 存量牌（R 冷藏櫃、有存量的 L 飲料機）永遠畫在廚師名牌、手持物泡泡與喊話之後 */
  private drawStockPills(f: OverlayFrame, rect: ScreenRect): void {
    const [ox, oy, rw, rh] = rect;
    const { u } = f;
    for (const s of f.map.stations) {
      if (s.x < ox || s.x > ox + rw - 1 || s.y < oy || s.y > oy + rh - 1) continue;
      const wire = f.entities.get(s.id) as StationWire | undefined;
      if (!wire?.stk) continue;
      const { n, cap, idx, item } = wire.stk;
      const empty = n === 0;
      const pair = stockPairColor(item, idx);
      const at = this.stockPillAt(f, s);
      const pulse = empty ? 1 + Math.sin(this.t * 10) * 0.08 : 1;
      // 小圖和數字中間留空，牌子寬度照字寬算，數字不會被小圖壓到（問題 82）
      const label = `${n}/${cap}`;
      const size = 11.5 * u;
      this.c.font = `900 ${size}px ${FONT}`;
      const textW = this.c.measureText(label).width;
      const pic = 20 * u * pulse;
      const gap = 2.5 * u;
      const content = pic + gap + textW;
      const pw = Math.max(40 * u * pulse, content + 7 * u);
      const ph = 20 * u * pulse;
      // 左右緊鄰的兩塊往兩邊讓開，後畫的那塊才不會壓到前一塊的份數
      let shift = 0;
      for (const o of f.map.stations) {
        if (o.y !== s.y || Math.abs(o.x - s.x) !== 1) continue;
        if (!(f.entities.get(o.id) as StationWire | undefined)?.stk) continue;
        const apart = Math.abs(this.stockPillAt(f, o).x - at.x);
        shift += Math.sign(s.x - o.x) * Math.max(0, (pw + 3 * u - apart) / 2);
      }
      const pos = { x: at.x + shift, y: at.y };
      const fill = empty ? MOOD.red : n === 1 ? HEAT : CREAM;
      const border = empty ? CREAM : pair.edge;
      this.capsule(pos.x, pos.y, pw, ph, fill, border);
      // 左邊是存的那一樣，右邊是還剩幾份
      const left = pos.x - content / 2;
      this.picture(stockPic(item), left + pic / 2, pos.y, pic, pic);
      this.text(label, left + pic + gap + textW / 2, pos.y + 0.5 * u, size, empty ? CREAM : INK);
    }
  }

  /** 2-5 校門口：備餐檯 N／攤位架 J 份數牌，以及排隊學生頭上想要的餐點泡泡（永遠畫在廚師之上） */
  private drawBellOverlays(f: OverlayFrame, rect: ScreenRect): void {
    const bell = f.level.bell;
    const b = f.entities.get('b') as unknown as BellWire | undefined;
    if (!bell || !b) return;
    const [ox, oy, rw, rh] = rect;
    const { w, h } = f.map.grid;
    const { u } = f;
    const inRect = (x: number, y: number) => x >= ox && x <= ox + rw - 1 && y >= oy && y <= oy + rh - 1;
    // 備餐檯 N
    const [px, py] = bell.prep[0]!;
    if (inRect(px, py)) {
      const pos = clearOfHud(project(f.view, worldX(w, px), 0.62, worldZ(h, py) + TILE * 0.48), f);
      this.capsule(pos.x, pos.y, 50 * u, 18 * u, b.prep.length > 0 ? HEAT : CREAM, INK);
      this.text(`備餐 ${b.prep.length}`, pos.x, pos.y + 0.5 * u, 10.5 * u, INK);
    }
    // 攤位架 J（共用兩格，畫在正中央）
    const sx = bell.stall.reduce((sum, p) => sum + p[0], 0) / bell.stall.length;
    const sy = bell.stall.reduce((sum, p) => sum + p[1], 0) / bell.stall.length;
    if (bell.stall.some(([x, y]) => inRect(x, y))) {
      const pos = clearOfHud(project(f.view, worldX(w, sx), 0.85, worldZ(h, sy) - TILE * 0.25), f);
      const empty = b.stall.length === 0 && b.active;
      const full = b.stall.length >= b.cap;
      this.capsule(
        pos.x,
        pos.y,
        58 * u,
        19 * u,
        empty ? MOOD.red : full ? '#e9ffe4' : CREAM,
        empty ? CREAM : full ? '#1f7a30' : INK,
      );
      this.text(
        `攤位 ${b.stall.length}/${b.cap}`,
        pos.x,
        pos.y + 0.5 * u,
        10.5 * u,
        empty ? CREAM : full ? '#1f7a30' : INK,
      );
    }
    // 排隊／走進來的學生頭上小泡泡（只畫餐點圖示，精簡不擋人）
    const urgent = b.active && b.at - f.tick <= 10 * 20;
    for (const s of b.students) {
      if (f.tick < s.k1) continue;
      const qxy = bell.queue[s.slot] ?? bell.queue[0]!;
      if (!inRect(qxy[0], qxy[1])) continue;
      const head = project(f.view, worldX(w, qxy[0]), 1.08, worldZ(h, qxy[1]));
      const size = 24 * u;
      this.capsule(head.x, head.y - 16 * u, size + 6 * u, size, CREAM, urgent ? MOOD.red : MOOD.green);
      this.picture(s.r, head.x, head.y - 16 * u, 20 * u, 20 * u);
    }
  }

  /** 教學框選：一圈會呼吸的黃框，只畫框不蓋住東西（問題 83） */
  private drawMarks(f: OverlayFrame, [ox, oy, rw, rh]: ScreenRect): void {
    const { c } = this;
    const { w, h } = f.map.grid;
    const half = (TILE / 2) * (0.92 + 0.06 * Math.sin(this.t * 5));
    for (const m of f.marks ?? []) {
      if (m.x < ox || m.x > ox + rw - 1 || m.y < oy || m.y > oy + rh - 1) continue;
      const [x, z] = [worldX(w, m.x), worldZ(h, m.y)];
      const height = m.floor ? 0.03 : TOP;
      const corners = [
        [-half, -half],
        [half, -half],
        [half, half],
        [-half, half],
      ].map(([dx, dz]) => project(f.view, x + dx!, height, z + dz!));
      c.beginPath();
      for (const [i, p] of corners.entries()) {
        if (i === 0) c.moveTo(p.x, p.y);
        else c.lineTo(p.x, p.y);
      }
      c.closePath();
      c.lineJoin = 'round';
      c.lineWidth = 5 * f.u;
      c.strokeStyle = INK;
      c.stroke();
      c.lineWidth = 2.6 * f.u;
      c.strokeStyle = MARK;
      c.stroke();
    }
  }

  /** 外帶窗口掛「外帶」牌；手上的東西有外帶客人在等，整格框起來寫「交這裡」（問題 86） */
  private drawWindows(f: OverlayFrame, [ox, oy, rw, rh]: ScreenRect): void {
    const chef = f.entities.get(`c${f.me}`) as unknown as ChefWire | undefined;
    const signs = windowSigns(f.level, f.map, f.entities, chef?.h).filter(
      ({ station: s }) => s.x >= ox && s.x <= ox + rw - 1 && s.y >= oy && s.y <= oy + rh - 1,
    );
    if (signs.length === 0) return;
    this.drawMarks({ ...f, marks: signs.filter((w) => w.ready).map((w) => w.station) }, [ox, oy, rw, rh]);
    const { w, h } = f.map.grid;
    const { u } = f;
    for (const { station: s, ready } of signs) {
      const at = project(f.view, worldX(w, s.x), TOP, worldZ(h, s.y) + SIGN.down);
      const text = ready ? '交這裡' : '外帶';
      const [bw, bh] = [(ready ? SIGN.w : 30) * u, SIGN.h * u];
      this.capsule(at.x, at.y, bw, bh, ready ? MARK : CREAM, INK);
      this.text(text, at.x, at.y + 0.5 * u, 10 * u, INK);
    }
  }

  /** 補貨檯的食材牌（問題 82：不能只靠顏色圓點）。配對色當框當輔助 */
  private restockTagAt(f: OverlayFrame, s: Station): Box & { point: TagPoint } {
    const { w, h } = f.map.grid;
    const box = restockTagBox(f.view, f.map, s, f.u, [worldX(w, s.x), worldZ(h, s.y)], f.safe);
    const c = clearOfHud({ x: box.x + box.w / 2, y: box.y + box.h / 2 }, f);
    return { ...box, x: c.x - box.w / 2, y: c.y - box.h / 2 };
  }

  private restockTag(f: OverlayFrame, s: Station, pairIdx: number): void {
    const { c } = this;
    const { u } = f;
    const pair = stockPairColor(s.stock?.item, pairIdx);
    const box = this.restockTagAt(f, s);
    const [x, y] = [box.x + box.w / 2, box.y + box.h / 2];
    if (box.point !== 'down') {
      // 尖角指回它的補貨檯（往旁邊挪的指左右，挪到下面的指上面）
      const [dx, dy] = box.point === 'up' ? [0, -1] : box.point === 'left' ? [-1, 0] : [1, 0];
      const [ex, ey] = [x + (dx * box.w) / 2, y + (dy * box.h) / 2];
      c.beginPath();
      c.moveTo(ex - dx * u - dy * 5 * u, ey - dy * u - dx * 5 * u);
      c.lineTo(ex + dx * 6 * u, ey + dy * 6 * u);
      c.lineTo(ex - dx * u + dy * 5 * u, ey - dy * u + dx * 5 * u);
      c.lineWidth = 3;
      c.strokeStyle = pair.edge;
      c.stroke();
      c.fillStyle = pair.light;
      c.fill();
    }
    this.capsule(x, y, box.w, box.h, pair.light, pair.edge, box.point === 'down' ? 5 * u : undefined);
    if (s.stock) this.picture(stockPic(s.stock.item), x, y, box.w - 3 * u, box.h - 3 * u);
  }

  private station(
    s: Station,
    wire: StationWire,
    tick: number,
    at: Point,
    u: number,
    cell: number,
    f: OverlayFrame,
  ): void {
    if (s.kind === 'supply' && wire.pair !== undefined) {
      this.restockTag(f, s, wire.pair);
      return;
    }
    if (s.kind === 'buffet' && wire.buf) {
      const { stock, cap } = wire.buf;
      const empty = stock === 0;
      const { dish } = wire.buf;
      const pulse = empty ? 1 + Math.sin(this.t * 10) * 0.06 : 1;
      // 牌子往廚房側挪開菜盤（問題 45），at 是牌子中心。左邊是菜的小圖，右邊是還剩幾份
      const pw = Math.min(46 * u, cell - 4) * pulse;
      const ph = 20 * u * pulse;
      const py = at.y;
      this.capsule(at.x, py, pw, ph, empty ? MOOD.red : stock === 1 ? HEAT : CREAM, empty ? CREAM : INK);
      const pic = Math.min(20 * u, pw * 0.48);
      this.picture(dish, at.x - pw / 2 + pic * 0.56, py, pic, pic);
      // 數字置中在小圖右邊剩下的地方，不壓到圖
      const size = Math.min(12.5 * u, pw * 0.285);
      this.text(`${stock}/${cap}`, at.x + pw * 0.265, py + 0.5 * u, size, empty ? CREAM : INK);
      return;
    }
    if (wire.fire) {
      const pulse = 1 + Math.sin(this.t * 10) * 0.12;
      this.dot({ x: at.x, y: at.y - 14 }, 12 * pulse, MOOD.red);
      this.text('!', at.x, at.y - 13, 17, CREAM);
      if (wire.w) this.pie({ x: at.x, y: at.y - 14 }, 17, workDone(wire.w, tick) / wire.w.n, WATER);
      return;
    }
    if (wire.w) {
      const done = workDone(wire.w, tick) / wire.w.n;
      if (done > 0) this.pie(at, 13, done, s.kind === 'sink' ? WATER : MOOD.green);
      return;
    }
    // 疊著幾個乾淨的：3D 的盤子／碗很薄，看不出幾個，標數字
    if (s.kind === 'sink' && (wire.n ?? 0) > 0 && (wire.nb ?? 0) > 0) {
      this.text(`盤${wire.n} 碗${wire.nb}`, at.x, at.y, 11.5 * u, CREAM, INK);
    } else {
      const stacked = s.kind === 'sink' ? (wire.n ?? 0) + (wire.nb ?? 0) : cleanOn(s, wire);
      if (stacked > 1) this.text(`×${stacked}`, at.x, at.y, 14 * u, CREAM, INK);
    }
    if (!wire.cook || !s.item) return;
    const process = s.item as Process;
    const state = heatState(process, wire.cook, tick);
    if (state === 'cooking') {
      this.pie(at, 14, (tick - (wire.cook.k ?? tick)) / cookTicks(process), MOOD.yellow);
    } else if (state === 'done') {
      this.dot({ x: at.x + 12, y: at.y - 8 }, 9, MOOD.green, CREAM);
      this.tickMark({ x: at.x + 12, y: at.y - 8 }, 4.5);
      if (wire.cook.s > 1) this.text(`×${wire.cook.s}`, at.x - 12, at.y - 8, 13, CREAM, INK);
    } else if (state === 'warn') {
      if (Math.sin(this.t * 14) > -0.35) {
        const p = { x: at.x, y: at.y - 10 };
        const { c } = this;
        c.beginPath();
        c.moveTo(p.x, p.y - 13);
        c.lineTo(p.x + 14, p.y + 11);
        c.lineTo(p.x - 14, p.y + 11);
        c.closePath();
        c.fillStyle = HEAT;
        c.fill();
        c.strokeStyle = INK;
        c.lineWidth = 2.5;
        c.stroke();
        this.text('!', p.x, p.y + 3, 16, MOOD.red);
      }
    } else this.text('✕', at.x, at.y - 6, 18, MOOD.red, CREAM);
  }

  // ───────── 客人 ─────────
  private callee(f: OverlayFrame, call: CallView): string {
    return call.seat === null ? '誰都可以' : (f.people.find((p) => p.seat === call.seat)?.name ?? '');
  }

  /** 計算每張單這一格要顯示哪些菜：剛送到的留 0.6 秒綠勾，之後移出；首次見到就已送到的直接不顯示（問題 67） */
  private visibleDishes(orders: readonly OrderView[]): Map<string, OrderView['dishes']> {
    const active = new Set(orders.map((o) => o.key));
    for (const key of this.dishSeen.keys()) {
      if (!active.has(key)) this.dishSeen.delete(key);
    }
    for (const [k, until] of this.dishFlash) {
      const orderKey = k.slice(0, k.lastIndexOf(':'));
      if (!active.has(orderKey) || until <= this.t) this.dishFlash.delete(k);
    }
    const out = new Map<string, OrderView['dishes']>();
    for (const o of orders) {
      const prev = this.dishSeen.get(o.key);
      if (o.asking || o.waiting) {
        out.set(o.key, o.dishes);
      } else {
        const shown: OrderView['dishes'] = [];
        for (let i = 0; i < o.dishes.length; i++) {
          const d = o.dishes[i]!;
          if (!d.done) {
            shown.push(d);
            continue;
          }
          const k = `${o.key}:${i}`;
          if (prev !== undefined && prev[i] === false) {
            this.dishFlash.set(k, this.t + DONE_FLASH_SEC);
            shown.push(d);
          } else if ((this.dishFlash.get(k) ?? -1) > this.t) {
            shown.push(d);
          }
        }
        out.set(o.key, shown);
      }
      this.dishSeen.set(
        o.key,
        o.dishes.map((d) => d.done),
      );
    }
    return out;
  }

  /** 泡泡的位置開關卡時算好，整局不動；畫面大小或區域變了才重算 */
  private arrange(
    f: OverlayFrame,
    orders: readonly OrderView[],
    visible: ReadonlyMap<string, OrderView['dishes']>,
    call: CallView | null,
    rect: ScreenRect,
  ): void {
    const { u, safe, waits } = f;
    const view = f.localView ?? f.view;
    const { tall = 0 } = f;
    const key = `${f.level.id}|${waits}|${rect.join(',')}|${tall}`;
    if (key !== this.key || view !== this.planned) {
      [this.key, this.planned] = [key, view];
      this.plan = planBubbles(
        { level: f.level, map: f.map, view, u, safe, rect, tall },
        topNotes(f, view.width),
      );
      this.strip = null;
      this.partySpots.clear();
      this.strolls.clear();
    }
    const { plan } = this;
    this.now.clear();
    const put = (id: string, slot: Placed | undefined, place: Place | undefined, w: number) => {
      if (!slot || !place) return;
      const head = headOf(view, place);
      this.now.set(id, { head, box: within(slot, w * u, head.x) });
    };
    const taken = new Set<string>();
    if (f.level.seating?.ordersPerTable) {
      // 整桌一起點菜：每桌一個泡泡置中在桌子上方，避開候位人數牌並依 b.id 對回各桌（placeBubbles 會依空間排序）
      const [ox, oy, rw, rh] = rect;
      const sight: Sight = { level: f.level, map: f.map, view, u, safe, rect, tall: f.tall };
      const hostNow = hostGroupsOf(f.entities, f.level, f.tick, f.map, f.chefs).filter(
        (g) => g.x >= ox && g.x <= ox + rw - 1 && g.y >= oy && g.y <= oy + rh - 1,
      );
      const badgeAvoid = layoutHostBadges(hostNow, f.view, f.map, u, safe, null).map((b) => b.badgeBox);
      const tableAsks = orders.flatMap((o) => {
        const w = bubbleWidth(o, visible.get(o.key) ?? o.dishes);
        if (w <= 0 || !o.table) return [];
        const chair = f.map.byId.get(o.table);
        const def = chair?.table !== undefined ? f.level.tables?.[chair.table] : undefined;
        if (!def) return [];
        const [tw, th] = def.size;
        const cx = worldX(rw, def.at[0] + (tw - 1) / 2 - ox);
        const cz = worldZ(rh, def.at[1] + (th - 1) / 2 - oy);
        const top = project(view, cx, 0.72, cz);
        const chin = project(view, cx, 0.42, cz);
        return [{ key: o.key, head: { x: top.x, y: top.y, chin: chin.y }, w: w * u, h: BUBBLE.h * u }];
      });
      const around = aroundOf(sight, [...topNotes(f, view.width), ...badgeAvoid]);
      const placedById = new Map(
        placeBubbles(
          tableAsks.map((a) => ({ id: a.key, x: a.head.x, y: a.head.y, chin: a.head.chin, w: a.w, h: a.h })),
          around,
        ).map((b) => [b.id, b]),
      );
      for (const a of tableAsks) {
        const box = placedById.get(a.key);
        if (box) this.now.set(a.key, { head: a.head, box });
      }
    } else {
      for (const o of orders) {
        const w = bubbleWidth(o, visible.get(o.key) ?? o.dishes);
        if (w <= 0) continue;
        const at = placeId(o.table ?? undefined, o.stand);
        taken.add(at);
        if (!f.away?.has(o.key)) put(o.key, plan.orders.get(at), plan.places.get(at), w);
      }
    }
    this.follow(f, orders, visible, rect);
    if (!call) {
      // 錢收完了：那一條要跟著收掉（問題 65）
      this.strip = null;
      return;
    }
    const at = placeId(call.at, call.stand);
    const place = plan.places.get(at);
    const both = taken.has(at) && place !== undefined;
    const slot = (both ? plan.spares : plan.pays).get(at);
    put(PAYER, slot, both ? shifted(place) : place, payWidth(this.callee(f, call)));
    if (call.seat !== f.me) this.strip = null;
    else this.strip ??= this.stripAt(f);
  }

  /** 離開座位的客人：泡泡跟著他走；座位上還缺飲料的話留一個小牌子 */
  private follow(
    f: OverlayFrame,
    orders: readonly OrderView[],
    visible: ReadonlyMap<string, OrderView['dishes']>,
    rect: ScreenRect,
  ): void {
    this.drinks = [];
    const away = f.away;
    if (!away?.size) return;
    const { u, safe } = f;
    const view = f.localView ?? f.view;
    const [ox, oy, rw, rh] = rect;
    const sight: Sight = { level: f.level, map: f.map, view, u, safe, rect, tall: f.tall };
    const here = orders.flatMap((o) => {
      const g = away.get(o.key);
      if (!g || g.x < ox - 0.5 || g.x > ox + rw - 0.5 || g.y < oy - 0.5 || g.y > oy + rh - 0.5) return [];
      const head = headOf(view, { x: worldX(rw, g.x - ox), y: f.tall ?? 0, z: worldZ(rh, g.y - oy) });
      return [{ o, g, head }];
    });
    for (const { o, g } of here) {
      const dish = o.dishes.find((d) => !d.done && recipeOf(d.id).container === null)?.id;
      const place = this.plan.places.get(g.at);
      if (!dish || !place) continue;
      const head = headOf(view, place);
      this.drinks.push({ dish, box: { x: head.x - 17 * u, y: head.y - 4 * u, w: 34 * u, h: 28 * u } });
    }
    const faces = here.map(({ o, head }) => ({ id: o.key, ...head, w: 0, h: 0 }));
    for (const { o, g, head } of here) {
      const bw = bubbleWidth(o, visible.get(o.key) ?? o.dishes);
      if (bw <= 0) continue;
      const [w, h] = [bw * u, BUBBLE.h * u];
      const others = [...this.now.values()].map((n) => framed(n.box, BUBBLE.edge * u));
      others.push(...this.drinks.map((d) => d.box));
      const at = `${w}|${g.x.toFixed(2)},${g.y.toFixed(2)}`;
      const old = this.strolls.get(o.key);
      let box =
        !g.moving && old?.at === at && !others.some((b) => cover(framed(old.box, BUBBLE.edge * u), b) > 0)
          ? old.box
          : null;
      if (!box && !g.moving) {
        box = placeOne({ id: o.key, ...head, w, h }, faces, aroundOf(sight, others));
        if (box) this.strolls.set(o.key, { at, box });
      }
      if (!box) {
        // 走路中（或實在沒空位）：就放在頭上，不超出畫面
        const area = areaOf(sight);
        const x = Math.min(area.x + area.w - w, Math.max(area.x, head.x - w / 2));
        const y = Math.max(area.y, head.y - h - 8 * u);
        box = { id: o.key, x, y, w, h, side: 'above' };
      }
      this.now.set(o.key, { head, box });
    }
  }

  /** 空座位上的小牌子：這一桌還缺這杯 */
  private drinkChip(b: Box, dish: string, u: number): void {
    const [x, y] = [b.x + b.w / 2, b.y + b.h / 2];
    this.capsule(x, y, b.w, b.h, CREAM, INK);
    this.picture(dish, x, y, 26 * u, 23 * u);
  }

  /** 「客人叫你收錢」那一條放哪裡：上緣或食譜欄上面，挑沒蓋到客人、泡泡和爐火的地方，盡量靠上面中間 */
  private stripAt(f: OverlayFrame): Box {
    const { view, level, map, u, safe } = f;
    const rect = f.rect ?? wholeMap(map);
    const scenery = sceneryOf({ level, map, view, u, safe, rect, tall: f.tall });
    const avoid: StripAvoid[] = [
      // 工作檯和食材箱最不能蓋：蓋住了就看不到要拿什麼、切到哪裡
      ...scenery.tops.map((box) => ({ box, weight: 10 })),
      ...scenery.plates.map(({ box }) => ({ box, weight: 10 })),
      ...scenery.stocks.map((box) => ({ box, weight: 4 })),
      ...map.stations
        .filter((st) => st.kind === 'stove')
        .map((st) => this.badgeAt(f, st))
        .map((at) => ({ box: { x: at.x - 16, y: at.y - 16, w: 32, h: 32 }, weight: 1 })),
    ];
    for (const { box, head } of this.now.values()) {
      avoid.push({ box: framed(box, BUBBLE.edge * u), weight: 1 });
      avoid.push({
        box: { x: head.x - 12 * u, y: head.y, w: 24 * u, h: head.chin - head.y },
        weight: 1,
      });
    }
    return payStripPlace({ view, u, safe }, avoid);
  }

  /** 一個泡泡：畫外框和尖角，內容由 inside 畫 */
  private bubble(
    f: OverlayFrame,
    id: string,
    tone: keyof typeof MOOD | 'pay',
    inside: (box: Box) => void,
    late: boolean,
  ): void {
    const now = this.now.get(id);
    if (!now) return;
    const { box, head } = now;
    const age = (this.ages.get(id) ?? 0) + this.step;
    this.ages.set(id, age);

    const { c } = this;
    const { u } = f;
    const call = tone === 'pay' ? callView(f.entities, f.tick) : null;
    const edge = tone !== 'pay' ? MOOD[tone] : call?.seat == null ? INK : deep(seatColor(call.seat));
    c.save();
    // 剛出現時彈一下；快要走人時左右晃，趕時間不只靠顏色
    const pop = Math.min(1, age / 0.18);
    const [cx, cy] = [box.x + box.w / 2, box.y + box.h / 2];
    c.translate(cx + (late ? Math.sin(this.t * 24) * 1.6 : 0), cy);
    c.scale(0.7 + 0.3 * pop, 0.7 + 0.3 * pop);
    c.translate(-cx, -cy);
    this.shell(box, box.side, head, edge, tone === 'pay' ? PAPER : CREAM, u, f.level.id === '1-4');
    inside(box);
    c.restore();
  }

  private shell(
    b: Box,
    side: Placed['side'],
    head: Point & { chin: number },
    edge: string,
    fill: string,
    u: number,
    shortTail = false,
  ) {
    const { c } = this;
    const [t, k] = [7 * u, 14 * u];
    c.beginPath();
    c.roundRect(b.x, b.y, b.w, b.h, b.h / 2);
    // 尖角要和外框同一個方向（順時針），疊到的地方才不會被挖空
    const spike = (from: Point, tip: Point, to: Point) => {
      c.moveTo(from.x, from.y);
      c.lineTo(tip.x, tip.y);
      c.lineTo(to.x, to.y);
    };
    const long = bubbleTailLength(side, b, head, u, shortTail);
    if (side === 'above' || side === 'below') {
      const x = Math.min(b.x + b.w - k, Math.max(b.x + k, head.x));
      const tip = Math.min(x + long, Math.max(x - long, head.x));
      const [l, r] = [x - t, x + t];
      if (side === 'above') {
        const y = b.y + b.h - 1;
        spike({ x: r, y }, { x: tip, y: y + 1 + long }, { x: l, y });
      } else spike({ x: l, y: b.y + 1 }, { x: tip, y: b.y - long }, { x: r, y: b.y + 1 });
    } else {
      const y = b.y + b.h / 2;
      if (side === 'right') {
        const x = b.x + 4 * u;
        spike({ x, y: y + t }, { x: b.x - long, y }, { x, y: y - t });
      } else {
        const x = b.x + b.w - 4 * u;
        spike({ x, y: y - t }, { x: b.x + b.w + long, y }, { x, y: y + t });
      }
    }
    c.save();
    c.shadowColor = 'rgba(69,49,31,.45)';
    c.shadowBlur = 5 * u;
    c.shadowOffsetY = 2 * u;
    c.lineWidth = 5 * u;
    c.strokeStyle = edge;
    c.stroke();
    c.restore();
    c.fillStyle = fill;
    c.fill();
  }

  /** 耐心圓餅：剩多少就剩多大一塊 */
  private patience(x: number, y: number, r: number, left: number, color: string): void {
    const { c } = this;
    c.beginPath();
    c.arc(x, y, r, 0, Math.PI * 2);
    c.fillStyle = DIM;
    c.fill();
    c.strokeStyle = 'rgba(69,49,31,.35)';
    c.lineWidth = 1.5;
    c.stroke();
    if (left <= 0) return;
    c.beginPath();
    c.moveTo(x, y);
    // 從 12 點鐘方向順時針吃掉
    c.arc(x, y, r, -Math.PI / 2 + Math.PI * 2 * (1 - left), Math.PI * 1.5);
    c.closePath();
    c.fillStyle = color;
    c.fill();
  }

  /** 外帶排隊的小圓泡泡：菜的圖，右下角耐心圓餅（問題 86） */
  private chip(b: Box, pic: string, left: number, color: string, u: number): void {
    this.picture(pic, b.x + b.w / 2, b.y + b.h / 2 - 0.5 * u, 26 * u, 24 * u);
    this.patience(b.x + b.w - 4 * u, b.y + b.h - 4 * u, 6.5 * u, left, color);
  }

  private order(b: Box, o: OrderView, dishes: OrderView['dishes'], u: number, ware: string): void {
    const y = b.y + b.h / 2;
    const [first] = dishes;
    if (b.w < BUBBLE.one * u - 1 && first) {
      this.chip(b, first.id, o.left, MOOD[o.mood], u);
      return;
    }
    this.patience(b.x + 16 * u, y, 10 * u, o.left, MOOD[o.mood]);
    if (o.asking) {
      this.text('點餐', b.x + 46 * u, y + 0.5 * u, 15 * u, INK);
    } else if (o.waiting === 'plate') {
      // 只有空盤和耐心：還不知道他要吃什麼
      this.picture(ware, b.x + 43 * u, y, 31 * u, 28 * u);
    } else if (o.waiting === 'think') {
      this.text('…', b.x + 43 * u, y - 3 * u, 20 * u, INK);
    } else {
      let x = b.x + 43 * u;
      for (const d of dishes) {
        this.c.globalAlpha = d.done ? 0.35 : 1;
        this.picture(d.id, x, y, 31 * u, 28 * u);
        this.c.globalAlpha = 1;
        if (d.done) {
          this.dot({ x, y }, 8 * u, MOOD.green, CREAM);
          this.tickMark({ x, y }, 4 * u);
        }
        x += BUBBLE.more * u;
        if (d.more === undefined) continue;
        if (d.more > 0) this.text(`×${d.more}`, x, y + 0.5 * u, 17 * u, INK);
        x += BUBBLE.more * u;
      }
    }
    if (!o.hurry) return;
    const { c } = this;
    c.beginPath();
    c.roundRect(b.x + b.w - 18 * u, b.y + b.h - 13 * u, 16 * u, 13 * u, 6 * u);
    c.fillStyle = MOOD.red;
    c.fill();
    this.text('急', b.x + b.w - 10 * u, b.y + b.h - 6 * u, 11 * u, CREAM);
  }

  /** 只有結帳才指名：寫出叫的是誰，等太久變成誰都可以 */
  private pay(b: Box, call: CallView, f: OverlayFrame): void {
    const { c } = this;
    const { u } = f;
    const y = b.y + b.h / 2;
    const who = f.people.find((p) => p.seat === call.seat);
    // 排隊的位子只放得下小圓泡泡：畫頭像（誰都可以就畫金幣）
    if (b.w < BUBBLE.one * u - 1) {
      const pic = who?.look ? facePic(who.look) : COIN;
      this.chip(b, pic, call.left, MOOD[moodOf(call.left)], u);
      return;
    }
    this.patience(b.x + 16 * u, y, 10 * u, call.left, MOOD[moodOf(call.left)]);
    const [x, r] = [b.x + 43 * u, 12 * u];
    if (who?.look) {
      c.save();
      c.beginPath();
      c.arc(x, y, r, 0, Math.PI * 2);
      c.lineWidth = 3.5 * u;
      c.strokeStyle = deep(seatColor(who.seat));
      c.stroke();
      c.fillStyle = CREAM;
      c.fill();
      c.clip();
      this.picture(facePic(who.look), x, y, r * 2, r * 2);
      c.restore();
      this.picture(COIN, x + 11 * u, y - 10 * u, 14 * u, 14 * u);
    } else this.picture(COIN, x, y, 24 * u, 24 * u);
    const room = b.x + b.w - (x + r + 4 * u) - 6 * u;
    c.textAlign = 'left';
    const color = who ? deep(seatColor(who.seat)) : INK;
    this.text(this.short(this.callee(f, call), 13 * u, room), x + r + 5 * u, y + 0.5 * u, 13 * u, color);
    c.textAlign = 'center';
  }

  /** 叫到自己時，上緣多一條提示 */
  private called({ x, y: top, w, h }: Box, f: OverlayFrame): void {
    const { c } = this;
    const { u } = f;
    const y = top + Math.sin(this.t * 6) * 1.2;
    c.beginPath();
    c.roundRect(x, y, w, h, 13 * u);
    c.lineWidth = 4 * u;
    c.strokeStyle = CREAM;
    c.stroke();
    c.fillStyle = deep(seatColor(f.me));
    c.fill();
    this.picture(COIN, x + 20 * u, y + h / 2, 19 * u, 19 * u);
    this.text('客人叫你收錢', x + 80 * u, y + h / 2 + 0.5 * u, 15 * u, CREAM);
  }

  /** 從自己指向叫你的客人。走近了就不用指 */
  private arrow(f: OverlayFrame): void {
    const me = f.people.find((p) => p.seat === f.me);
    const to = this.now.get(PAYER)?.head;
    if (!me || !to) return;
    const { u } = f;
    const from = project(f.view, me.x, 0.3, me.z);
    const [dx, dy] = [to.x - from.x, to.y - from.y];
    if (Math.hypot(dx, dy) < 80 * u) return;
    const { c } = this;
    const a = Math.atan2(dy, dx);
    const near = {
      x: from.x + Math.cos(a) * 50 * u - 24 * u,
      y: from.y + Math.sin(a) * 50 * u - 24 * u,
      w: 48 * u,
      h: 48 * u,
    };
    // 被泡泡蓋住一半的箭頭看不懂；這時候已經在客人旁邊了
    if ([...this.now.values()].some((b) => cover(b.box, near) > 0)) return;
    for (let i = 0; i < 3; i++) {
      const d = (32 + i * 12 + ((this.t * 24) % 12)) * u;
      c.save();
      c.translate(from.x + Math.cos(a) * d, from.y + Math.sin(a) * d);
      c.rotate(a);
      c.beginPath();
      c.moveTo(-4 * u, -7 * u);
      c.lineTo(5 * u, 0);
      c.lineTo(-4 * u, 7 * u);
      c.lineWidth = 7 * u;
      c.strokeStyle = CREAM;
      c.stroke();
      c.lineWidth = 4 * u;
      c.strokeStyle = deep(seatColor(f.me));
      c.stroke();
      c.restore();
    }
  }

  // ───────── 人 ─────────
  /** 一塊名牌。自己的是深底白字，別人是淺底，底下一條座位顏色。ring：拉了指線的，外框也用座位顏色 */
  private tag(
    x: number,
    y: number,
    label: string,
    w: number,
    p: Person,
    me: boolean,
    u: number,
    ring = false,
  ): void {
    const { c } = this;
    const h = 15 * u;
    c.globalAlpha = p.on ? 1 : 0.75;
    c.beginPath();
    c.roundRect(x - w / 2, y, w, h, 7 * u);
    c.fillStyle = me ? deep(seatColor(p.seat)) : 'rgba(255,253,247,.94)';
    c.fill();
    if (!me) {
      c.save();
      c.clip();
      c.fillStyle = seatColor(p.seat);
      c.fillRect(x - w / 2, y + h - 2.4 * u, w, 2.4 * u);
      c.restore();
    }
    if (ring) {
      c.beginPath();
      c.roundRect(x - w / 2, y, w, h, 7 * u);
      c.lineWidth = 1.8 * u;
      c.strokeStyle = me ? CREAM : seatColor(p.seat);
      c.stroke();
    }
    this.text(label, x, y + 7 * u, 11 * u, me ? CREAM : INK);
    c.globalAlpha = 1;
  }

  /** 名牌指回本人的線：座位顏色，白邊，尾端一個點 */
  private leader({ from, to }: { from: Point; to: Point }, color: string, u: number): void {
    const { c } = this;
    for (const [width, ink] of [
      [4 * u, CREAM],
      [2 * u, color],
    ] as const) {
      c.beginPath();
      c.moveTo(from.x, from.y);
      c.lineTo(to.x, to.y);
      c.lineWidth = width;
      c.strokeStyle = ink;
      c.stroke();
    }
    this.dot(to, 3 * u, color, CREAM);
  }

  /** 另一區邊緣提示：畫在對應邊緣，點擊區最少 44×44 px */
  private drawAlerts(f: OverlayFrame, alerts: readonly OffScreenAlert[]): void {
    const { c } = this;
    const { u } = f;
    const edge = alerts[0]!.edge;
    const chev = 10 * u;
    c.font = `900 ${12 * u}px ${FONT}`;
    const widths = alerts.map((a) => c.measureText(a.label).width + chev + 22 * u);

    const drawChevron = (cx: number, cy: number, dir: ScreenEdge, color: string) => {
      c.save();
      c.translate(cx, cy);
      const r = 4 * u;
      const rot =
        dir === 'right' ? 0 : dir === 'left' ? Math.PI : dir === 'bottom' ? Math.PI / 2 : -Math.PI / 2;
      c.rotate(rot);
      c.beginPath();
      c.moveTo(-r * 0.6, -r);
      c.lineTo(r * 0.8, 0);
      c.lineTo(-r * 0.6, r);
      c.lineWidth = 2.4 * u;
      c.strokeStyle = color;
      c.stroke();
      c.restore();
    };

    const drawOne = (a: OffScreenAlert, { x, y, w, h }: Box) => {
      const pulse = a.urgent || a.kind === 'burn' ? Math.sin(this.t * 10) * 1.4 : 0;
      const bx = x + (edge === 'left' || edge === 'right' ? pulse : 0);
      const by = y + (edge === 'top' || edge === 'bottom' ? pulse : 0);
      const partyClear = a.kind === 'party' && a.urgent;
      const fill = partyClear
        ? HEAT
        : a.urgent
          ? deep(seatColor(f.me))
          : a.kind === 'burn'
            ? MOOD.red
            : a.kind === 'call'
              ? PAPER
              : CREAM;
      const ink = partyClear ? INK : a.urgent || a.kind === 'burn' ? CREAM : INK;
      const border = partyClear ? INK : a.urgent ? CREAM : a.kind === 'burn' ? CREAM : INK;
      this.capsule(bx + w / 2, by + h / 2, w, h, fill, border);
      const onRight = edge === 'right';
      const chevX = onRight ? bx + w - 12 * u : bx + 12 * u;
      drawChevron(chevX, by + h / 2, edge, ink);
      const textX = onRight ? bx + (w - chev - 8 * u) / 2 : bx + chev + 8 * u + (w - chev - 8 * u) / 2;
      this.text(a.label, textX, by + h / 2 + 0.5 * u, 12 * u, ink);
      const hitW = Math.max(44, w);
      const hitH = Math.max(44, h);
      this.alertBoxes.push({
        x: x + w / 2 - hitW / 2,
        y: y + h / 2 - hitH / 2,
        w: hitW,
        h: hitH,
      });
    };

    const places = alertPlaces(widths, edge, f, this.strip);
    for (const [i, a] of alerts.entries()) drawOne(a, places[i]!);
  }

  /** 正在顯示火候、進度或餐檯／冷藏櫃存量的工作站，名牌不要蓋住 */
  private badges(f: OverlayFrame): Box[] {
    const { map, entities } = f;
    const out: Box[] = [];
    for (const s of map.stations) {
      const wire = entities.get(s.id) as StationWire | undefined;
      if (
        !wire?.cook &&
        !wire?.stk &&
        !(s.kind === 'supply' && wire?.pair !== undefined) &&
        !(s.kind === 'buffet' && wire?.buf) &&
        !(wire && cleanOn(s, wire) > 1)
      )
        continue;
      if (wire?.stk) {
        const p = this.stockPillAt(f, s);
        out.push({ x: p.x - 26 * f.u, y: p.y - 13 * f.u, w: 52 * f.u, h: 26 * f.u });
        continue;
      }
      if (s.kind === 'supply' && wire?.pair !== undefined) {
        out.push(framed(this.restockTagAt(f, s), 2));
        continue;
      }
      if (s.kind === 'buffet') {
        out.push(framed(this.stockBox(f, s), 2));
        continue;
      }
      const p = this.badgeAt(f, s);
      out.push({ x: p.x - 20, y: p.y - 14, w: 40, h: 28 });
    }
    return out;
  }

  /** 名牌和喊話都要讓開的東西 */
  private busy(f: OverlayFrame): Box[] {
    const { u, view } = f;
    return [
      ...[...this.now.values()].flatMap(({ box, head }) => [framed(box, BUBBLE.edge * u), faceOf(head, u)]),
      ...this.partySigns.map((s) => framed(s.box, BUBBLE.edge * u)),
      ...this.promptBoxes.map((box) => framed(box, 2 * u)),
      ...(this.strip ? [this.strip] : []),
      ...hudBoxes(view.width, u, f.safe),
      ...(f.hold ? [f.hold] : []),
      ...(f.level.bell ? [bellBarBox(view.width, u, f.safe)] : []),
      ...topNotes(f, view.width),
      ...coachNotes(f, f.view),
      ...this.badges(f),
    ];
  }

  /** 廚房裡的名牌：平常在腳下，被泡泡或別人擋到就換到頭上或旁邊 */
  private tags(f: OverlayFrame): Box[] {
    const { u, view } = f;
    const mine = (p: Person) => Number(p.seat === f.me);
    const people = [...f.people].sort((a, b) => mine(b) - mine(a));
    const labels = people.map((p) =>
      p.on ? this.short(p.name, 11 * u, KITCHEN_NAME * u) : `${this.short(p.name, 11 * u, 50 * u)} 斷線`,
    );
    this.c.font = `900 ${11 * u}px ${FONT}`;
    const boxes = placeTags(
      people.map((p, i) => ({ ...p, w: this.c.measureText(labels[i]!).width + 10 * u })),
      {
        view,
        u,
        bottom: f.safe.bottom,
        size: f.size ?? 1,
        taken: this.busy(f),
        boards: boardTops(view, f.map),
      },
      this.spots,
    );
    const bodies = people.map((p) => bodyBox(view, p.x, p.z, f.size ?? 1));
    const leads = boxes.map((box, i) =>
      leaderOf(
        box,
        bodies[i]!,
        bodies.filter((_, k) => k !== i),
        u,
      ),
    );
    // 先畫全部的指線，名牌蓋在上面
    for (const [i, lead] of leads.entries()) if (lead) this.leader(lead, seatColor(people[i]!.seat), u);
    for (const [i, p] of people.entries()) {
      const box = boxes[i]!;
      this.tag(box.x + box.w / 2, box.y, labels[i]!, box.w, p, p.seat === f.me, u, leads[i] !== null);
    }
    return boxes;
  }

  /** 大廳和結算：站成一排，名牌在頭上 */
  private names(v: View, people: readonly Person[], me: number, max: number, y: number): void {
    const u = Math.max(1, v.height / 375);
    for (const p of people) {
      const at = project(v, p.x, y, p.z);
      const label = this.short(p.name, 11 * u, max - 10 * u);
      this.c.font = `900 ${11 * u}px ${FONT}`;
      const w = this.c.measureText(label).width + 10 * u;
      const x = Math.min(v.width - w / 2 - 2, Math.max(w / 2 + 2, at.x));
      this.tag(x, at.y - 16 * u, label, w, p, p.seat === me, u);
      if (!p.on) this.text('斷線', x, at.y - 24 * u, 11 * u, INK, CREAM);
      const says = this.says(p);
      if (!says) continue;
      const wide = this.saysWidth(says, u);
      const left = Math.min(v.width - wide - 4, Math.max(4, at.x - wide / 2));
      // 名牌上面，斷線的字再上去
      const up = Math.max(4, at.y - (p.on ? 26 : 38) * u - SHOUT_H * u);
      const head = { x: at.x, y: at.y - (p.on ? 17 : 29) * u, chin: at.y };
      const box: Placed = { id: String(p.seat), side: 'above', x: left, y: up, w: wide, h: SHOUT_H * u };
      for (const words of [false, true]) this.shout(p, box, head, u, words);
    }
    this.hush();
  }

  // ───────── 喊話 ─────────
  private says(p: Person): string | null {
    const e = EMOTES[this.bubbles.get(p.seat)?.id ?? -1];
    return e ? `${e.icon} ${e.text}` : null;
  }
  private saysWidth(label: string, u: number): number {
    this.c.font = `900 ${13 * u}px ${FONT}`;
    return this.c.measureText(label).width + 22 * u;
  }

  /** 廚房裡的喊話：讓開名牌、訂單、按鈕、別人和食材箱 */
  /** 每個人手上拿的東西：頭上一顆圓的小圖，外圈是座位顏色（問題 31） */
  private held(f: OverlayFrame, tags: readonly Box[]): Box[] {
    const { u, view, safe } = f;
    const holding = f.people.filter((p) => p.holds);
    const boxes = placeHeld(
      holding.map((p) => ({ ...p, w: 0 })),
      f.people.map((p) => ({ ...p, w: 0 })),
      { view, u, size: f.size ?? 1, bottom: safe.bottom, taken: [...this.busy(f), ...tags] },
      this.heldSpots,
    );
    const bodies = holding.map((p) => bodyBox(view, p.x, p.z, f.size ?? 1));
    for (const [i, p] of holding.entries()) {
      const b = boxes[i]!;
      const [x, y] = [b.x + b.w / 2, b.y + b.h / 2];
      // 被擠到離本人遠了，拉一條線指回去
      const lead = leaderOf(
        b,
        bodies[i]!,
        bodies.filter((_, k) => k !== i),
        u,
      );
      if (lead) this.leader(lead, seatColor(p.seat), u);
      const { c } = this;
      c.beginPath();
      c.arc(x, y, b.w / 2, 0, Math.PI * 2);
      c.fillStyle = CREAM;
      c.fill();
      c.lineWidth = 2.2 * u;
      c.strokeStyle = seatColor(p.seat);
      c.stroke();
      this.picture(p.holds!, x, y, b.w * 0.82, b.h * 0.82);
    }
    return boxes;
  }

  private shouts(f: OverlayFrame, tags: readonly Box[]): void {
    const { u, view, safe, map } = f;
    const size = f.size ?? 1;
    const loud = f.people.filter((p) => this.says(p));
    if (loud.length > 0) {
      const cell = cellPixels(view);
      const crates = map.stations
        .filter((s) => s.kind === 'box')
        .map((s) => project(view, worldX(map.grid.w, s.x), TOP, worldZ(map.grid.h, s.y)))
        .map((p) => ({ x: p.x - cell * 0.4, y: p.y - cell * 0.5, w: cell * 0.8, h: cell * 0.8 }));
      const placed = placeShouts(
        loud.map((p) => ({ ...p, w: this.saysWidth(this.says(p)!, u) })),
        f.people.map((p) => ({ ...p, w: 0 })),
        {
          view,
          u,
          size,
          bottom: safe.bottom,
          left: safe.left,
          right: safe.right,
          taken: [...this.busy(f), ...tags],
          crates,
        },
        this.shoutSpots,
      );
      const heads = loud.map((p) => {
        const top = project(view, p.x, 1.02 * size, p.z);
        const foot = project(view, p.x, 0, p.z);
        return { ...top, chin: top.y + (foot.y - top.y) * 0.62 };
      });
      // 先畫全部的尖角，再把泡泡蓋上去：擠在一起時，別人的尖角才不會劃過字
      for (const words of [false, true])
        for (const [i, p] of loud.entries()) this.shout(p, placed[i]!, heads[i]!, u, words);
    }
    this.hush();
  }

  /** 一句喊話：座位顏色的外框，尖角指著說話的人，最後淡掉。words 是第二遍：只畫泡泡本身和字 */
  private shout(p: Person, box: Placed, head: Head, u: number, words: boolean): void {
    const label = this.says(p);
    if (!label) return;
    this.c.save();
    this.c.globalAlpha = Math.min(1, this.bubbles.get(p.seat)!.left / 0.3);
    if (words) {
      const edge = 2.5 * u;
      this.c.beginPath();
      this.c.roundRect(box.x - edge, box.y - edge, box.w + edge * 2, box.h + edge * 2, box.h / 2 + edge);
      this.c.clip();
    }
    this.shell(box, box.side, head, seatColor(p.seat), CREAM, u);
    if (words) this.text(label, box.x + box.w / 2, box.y + box.h / 2 + 0.5 * u, 13 * u, INK);
    this.c.restore();
  }
  private hush(): void {
    for (const [seat, b] of this.bubbles) {
      b.left -= this.step;
      if (b.left > 0) continue;
      this.bubbles.delete(seat);
      this.shoutSpots.delete(seat);
    }
  }

  private rise(f: OverlayFrame): void {
    this.floats = this.floats.filter((x) => x.age < 1.5);
    for (const x of this.floats) {
      x.age += f.dt;
      const at = project(f.view, x.x, x.y + x.age * 0.35, x.z);
      this.c.globalAlpha = Math.min(1, (1.5 - x.age) * 2.5);
      const pop = x.age < 0.15 ? 0.7 + x.age * 3 : 1.15 - Math.min(0.15, x.age - 0.15);
      this.text(x.text, at.x, at.y, 20 * pop, x.good ? HEAT : MOOD.red, x.good ? INK : CREAM);
      this.c.globalAlpha = 1;
    }
  }
}
