import type { StationWire } from '../../../shared/sim/types.ts';
import { type Box, BUBBLE, faceOf, framed, hudBoxes } from '../model/bubbles.ts';
import { openingGuestWalkTicks, walkingIn } from '../model/guests.ts';
import { bellBarBox } from '../model/hold.ts';
import { callView, type OrderView, orderViews } from '../model/hud.ts';
import { warePic } from '../model/pictures.ts';
import { boxesToFetch } from '../model/restock.ts';
import { type HostBadgeLayout, hitHostGroupBox } from '../model/seating.ts';
import { wholeMap } from '../model/seats.ts';
import { cellPixels, type Point, project, TILE, type View } from '../model/view.ts';
import { drawBellOverlays } from './overlay/bell.ts';
import { bubble, called, drinkChip, order, pay } from './overlay/bubble.ts';
import { arrow, drawAlerts } from './overlay/edges.ts';
import { Floats } from './overlay/floats.ts';
import { coachNotes, type OverlayFrame, PAYER, type Person, topNotes } from './overlay/frame.ts';
import { drawMarks, drawWindows } from './overlay/marks.ts';
import { type Icons, type MOOD, Pen } from './overlay/pen.ts';
import { People } from './overlay/people.ts';
import { Places } from './overlay/places.ts';
import { drawHostBadges, drawPartySigns, drawSeatTables } from './overlay/seating.ts';
import { badgeAt, badges, drawStockPills, station } from './overlay/stations.ts';

export type { OverlayFrame, Person } from './overlay/frame.ts';
export type { Icons } from './overlay/pen.ts';

/**
 * 疊在 3D 上面的 2D 畫布：進度環、客人的泡泡、名牌、飄字。
 * 用畫布而不是幾十個 DOM 元素，手機上每個畫格重畫才夠快。
 * 狀態一律同時用形狀（勾、驚嘆號、火）和顏色表示，不只靠顏色。
 *
 * 這個檔案只決定畫的先後順序和接點擊；各種東西怎麼畫在 overlay/ 裡。
 */
export class Overlay {
  private readonly pen: Pen;
  private readonly places = new Places();
  private readonly people: People;
  private readonly floats = new Floats();
  /** 另一區邊緣提示的點擊熱區（最少 44×44 px） */
  private alertBoxes: Box[] = [];
  /** 候位客人人數牌與互不重疊的點擊熱區 */
  private seatPrompts: { tid: number; box: Box }[] = [];
  /** 畫出來的帶位提示（含「先收碗盤」「坐不下」）：名牌、手持物和喊話讓開 */
  private promptBoxes: Box[] = [];
  private hostBadges: HostBadgeLayout[] = [];

  constructor(canvas: HTMLCanvasElement) {
    this.pen = new Pen(canvas);
    this.people = new People(this.pen);
  }

  set icons(icons: Icons) {
    this.pen.icons = icons;
  }

  float(text: string, good: boolean, x: number, y: number, z: number): void {
    this.floats.add(text, good, x, y, z);
  }
  emote(seat: number, id: number): void {
    this.people.emote(seat, id);
  }
  /** 點在畫布上的座標是否落在邊緣提示上 */
  hitAlert(at: Point): boolean {
    return this.alertBoxes.some((b) => at.x >= b.x && at.x <= b.x + b.w && at.y >= b.y && at.y <= b.y + b.h);
  }
  /** 點在哪一張單（或結帳）的泡泡上 */
  hitBubble(at: Point): string | null {
    for (const [key, { box }] of this.places.now) {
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
    this.floats.clear();
    this.places.clear();
    this.people.clear();
    this.alertBoxes = [];
    this.hostBadges = [];
    this.seatPrompts = [];
    this.promptBoxes = [];
    this.pen.wipe();
  }

  /** 由下到上一層一層畫；順序不能換 */
  draw(f: OverlayFrame): void {
    const { pen, places } = this;
    pen.begin(f.view, f.dt);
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
    if (f.level.seating?.mode === 'player') {
      const { prompts, boxes } = drawSeatTables(pen, f, rect);
      this.seatPrompts = prompts;
      this.promptBoxes = boxes;
    }

    for (const s of f.map.stations) {
      if (!inRect(s.x, s.y)) continue;
      const wire = f.entities.get(s.id) as StationWire | undefined;
      if (wire) station(pen, s, wire, f.tick, badgeAt(f, s), f.u, cell);
    }
    drawMarks(pen, f, rect);
    // 要補貨的箱子框起來（問題 98）
    drawMarks(pen, { ...f, marks: boxesToFetch(f.map, f.entities) }, rect);
    drawWindows(pen, f, rect);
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
    const visible = places.visibleDishes(orders, pen.t);
    places.arrange(f, orders, visible, call, rect);
    const signs = places.signs(f, rect);
    if (call?.seat === f.me && places.now.has(PAYER)) arrow(pen, f, places.now);
    const visiblePeople = f.people.filter((p) =>
      inRect(p.x / TILE + (w - 1) / 2, p.z / TILE + (h - 1) / 2, 0.6),
    );
    const filteredFrame = { ...f, people: visiblePeople };
    const tags = this.people.tags(filteredFrame, this.busy(filteredFrame));
    drawPartySigns(pen, signs, f.u);
    // 離客人遠的先畫，拉長的尖角才不會壓在別人的泡泡上
    const reach = (o: OrderView): number => {
      const at = places.now.get(o.key);
      return at ? Math.hypot(at.box.x + at.box.w / 2 - at.head.x, at.box.y - at.head.y) : 0;
    };
    for (const d of places.drinks) drinkChip(pen, d.box, d.dish, f.u);
    const ware = warePic(f.level.container ?? 'plate');
    for (const o of [...orders].sort((a, b) => reach(b) - reach(a)))
      this.bubble(
        f,
        o.key,
        o.mood,
        (box) => order(pen, box, o, visible.get(o.key) ?? o.dishes, f.u, ware),
        o.left < 0.2,
      );
    if (call) this.bubble(f, PAYER, 'pay', (box) => pay(pen, box, call, f), false);
    places.forget();
    if (places.strip) called(pen, places.strip, f);
    if (f.level.seating?.mode === 'player') this.hostBadges = drawHostBadges(pen, f, rect);
    if (f.alerts && f.alerts.length > 0) this.alertBoxes = drawAlerts(pen, f, f.alerts, places.strip);
    const held = this.people.held(filteredFrame, tags, this.busy(filteredFrame));
    this.people.shouts(filteredFrame, [...tags, ...held], () => this.busy(filteredFrame));
    drawStockPills(pen, f, rect);
    drawBellOverlays(pen, f, rect);
    this.floats.rise(pen, f);
  }

  /** 大廳：只有名牌和表情。apart：兩個人站多開（公尺） */
  drawLineUp(view: View, people: readonly Person[], me: number, dt: number, apart: number): void {
    this.pen.begin(view, dt);
    const gap = project(view, apart, 1.14, 0).x - project(view, 0, 1.14, 0).x;
    this.people.names(
      view,
      people,
      me,
      people.length > 1 ? gap - 8 : view.width / 2,
      people.length > 1 ? 0.86 : 1.08,
    );
  }

  private bubble(
    f: OverlayFrame,
    id: string,
    tone: keyof typeof MOOD | 'pay',
    inside: (box: Box) => void,
    late: boolean,
  ): void {
    const now = this.places.now.get(id);
    if (now) bubble(this.pen, f, now, this.places.age(id, this.pen.step), tone, inside, late);
  }

  /** 名牌和喊話都要讓開的東西 */
  private busy(f: OverlayFrame): Box[] {
    const { u, view } = f;
    const { now, partySigns, strip } = this.places;
    return [
      ...[...now.values()].flatMap(({ box, head }) => [framed(box, BUBBLE.edge * u), faceOf(head, u)]),
      ...partySigns.map((s) => framed(s.box, BUBBLE.edge * u)),
      ...this.promptBoxes.map((box) => framed(box, 2 * u)),
      ...(strip ? [strip] : []),
      ...hudBoxes(view.width, u, f.safe),
      ...(f.hold ? [f.hold] : []),
      ...(f.level.bell ? [bellBarBox(view.width, u, f.safe)] : []),
      ...topNotes(f, view.width),
      ...coachNotes(f, f.view),
      ...badges(f),
    ];
  }
}
