import type { LevelDef, StationDef } from '../../src/shared/levels/types.ts';
import {
  INGREDIENTS,
  type IngredientId,
  ingredientOf,
  isCut,
  parsePart,
  recipeById,
} from '../../src/shared/recipes.ts';
import {
  marksFor,
  orderInterval,
  patienceSeconds,
  planLevel,
  priceOfId,
} from '../../src/shared/sim/orders.ts';
import { TIER_NAMES } from '../../src/shared/sim/rules.ts';
import { play } from './play.ts';

/** 關卡文件由資料產生，保證數字和遊戲一致。設計意圖寫在這裡。改關卡後跑 `npm run docs:levels`。 */
const NOTES: Record<string, { adds: string; intent: string }> = {
  'first-soup': {
    adds: '拿、切、煮、裝盤、出餐；送出第一道菜（最多等 60 秒）才開始計時',
    intent: '只有一道菜、一條動線。鍋子要 10 秒，讓玩家自然發現「等的時候可以先切下一份」。',
  },
  'salad-morning': {
    adds: '一盤兩樣料、第二道食譜',
    intent: '沙拉不用煮，適合一人切一樣再合盤，第一次體會分工。砧板有三個，不會卡住。',
  },
  'plate-hill': {
    adds: '髒盤子要洗、一鍋兩樣料',
    intent: '盤子比訂單上限只多一個，不洗就沒得裝。中間的檯面把動線分成上下兩圈，四個人也不會擠在一起。',
  },
  'mind-the-fire': {
    adds: '燒焦後會著火、滅火',
    intent: '爐子在下排、出餐在右邊，端湯要繞一段，容易忘記另一鍋。右側有兩個出餐口，減少最後一步的塞車。',
  },
  'pot-and-pan': {
    adds: '平底鍋、同一盤要湯鍋和平底鍋兩種熟食',
    intent: '兩樣熟食時間要對上。蛋不用切、魚要切，讓兩道菜的節奏不同。',
  },
  'over-the-wall': {
    adds: '廚房隔成兩半，靠檯面傳遞',
    intent:
      '左邊有食材和水槽，右邊有爐子、盤子、出餐口，兩邊都不能自己完成。單人時小門打開；某一側的人全部斷線 10 秒，小門也會打開。',
  },
  'belt-express': {
    adds: '輸送帶',
    intent: '食材在左、鍋子在右，可以走過去也可以放輸送帶。末端滿了會排隊，要有人記得收。',
  },
  'sliding-kitchen': {
    adds: '中央流理台每 18 秒滑動一次，上面有一個爐子',
    intent: '路線會變，但任何時候都走得通。移動前有提示，不考反應，只考有沒有看一眼。',
  },
  'three-heads': {
    adds: '三道菜同時出現',
    intent: '六種食材排在上面，鍋子四個分兩處。沒有先講好誰顧哪個鍋，就會重複拿或燒焦。',
  },
  'messy-pot': {
    adds: '分隔廚房＋兩條反向輸送帶＋三道菜',
    intent:
      '最後一關把前面學的全部放在一起：蝦子要送到左邊切再送回來，沙拉要送到右邊裝盤，髒盤要送回左邊洗。',
  },
};

const DIR = ['往上', '往右', '往下', '往左'];

function describe(def: StationDef): string {
  const item = def.item ? (INGREDIENTS[def.item as IngredientId]?.name ?? def.item) : '';
  const moving = def.mover ? '（會移動）' : '';
  const names: Record<StationDef['kind'], string> = {
    counter: '檯面',
    box: `食材箱：${item}`,
    board: '砧板',
    stove: def.item === 'pan' ? '爐子＋平底鍋' : '爐子＋湯鍋',
    plates: '乾淨盤架',
    return: '髒盤回收處',
    sink: '水槽',
    serve: '出餐口',
    trash: '垃圾桶',
    belt: `輸送帶${DIR[def.dir ?? 1]}`,
    door: '小門',
  };
  return names[def.kind] + moving;
}

function steps(recipe: string): string {
  return recipeById(recipe)!
    .parts.map((part) => {
      const { ware, items } = parsePart(part);
      const list = items
        .map((i) => `${isCut(i) ? '切' : ''}${INGREDIENTS[ingredientOf(i) as IngredientId].name}`)
        .join('＋');
      return ware ? `${ware === 'pot' ? '煮' : '煎'}（${list}）` : list;
    })
    .join('、');
}

export function levelDoc(level: LevelDef, no: number): string {
  const note = NOTES[level.id];
  if (!note) throw new Error(`關卡 ${level.id} 還沒寫設計意圖（tests/helpers/level-docs.ts）`);
  const used = new Set(level.map.join(''));
  const legend = Object.entries(level.legend)
    .filter(([ch]) => used.has(ch))
    .map(([ch, def]) => `\`${ch}\` ${describe(def)}`)
    .join('、');
  const crews = [1, 2, 3, 4].map((crew) => {
    const plan = planLevel(level, crew);
    const { summary } = play(level, crew);
    const marks = marksFor(plan.max, level, crew).join('／');
    const cells = [
      `${crew} 人`,
      `${orderInterval(level, crew).toFixed(1)} 秒`,
      plan.planned,
      plan.plates,
      plan.max,
      marks,
      `${summary.score} 分，${summary.stars}★，送出 ${summary.served}、漏 ${summary.missed}`,
    ];
    return `| ${cells.join(' | ')} |`;
  });
  return `# 關卡 ${String(no).padStart(2, '0')}：${level.name}

> 摘要：${level.blurb}。新增機制：${note.adds}。1–4 人。
> 這份文件由關卡資料自動產生（\`npm run docs:levels\`），請改 \`src/shared/levels/campaign.ts\`，不要直接改這裡。

- 狀態：測試中（機器人試玩過，還沒有真人試玩）
- 編號：\`${level.id}\`
- 難度階段：${TIER_NAMES[level.tier]}
- 時間：${Math.floor(level.seconds / 60)}:${String(level.seconds % 60).padStart(2, '0')}
- 洗盤子：${level.dirty ? '要' : '不用'}；著火：${level.fire ? '會' : '不會'}

## 食譜
| 菜 | 做法 | 菜價 | W | 耐心 | 出現比重 |
|---|---|---|---|---|---|
${level.menu
  .map(
    (m) =>
      `| ${recipeById(m.r)!.name} | ${steps(m.r)} | ${priceOfId(m.r)} | ${m.w} 秒 | ${Math.round(patienceSeconds(m.w, level))} 秒 | ${m.share ?? 1} |`,
  )
  .join('\n')}

## 地圖
\`\`\`
${level.map.join('\n')}
\`\`\`
\`.\` 地板、\`1\`–\`4\` 出生點、${legend}

## 設計意圖
${note.intent}

## 依人數調整
| 人數 | 出單間隔 | 預定訂單 | 盤子 | M | 1★／2★／3★ | 測試機器人 |
|---|---|---|---|---|---|---|
${crews.join('\n')}

機器人照固定順序做事、不預測，但從不走錯也不發呆，分數不能當真人的標準。
`;
}

export function levelIndex(levels: readonly LevelDef[], before: string): string {
  const start = before.indexOf('## 關卡清單');
  const end = before.indexOf('## 關卡檔案範本');
  const rows = levels.map(
    (l, i) =>
      `| ${i + 1} | [${l.name}](${docName(l, i + 1)}) | ${TIER_NAMES[l.tier]} | ${NOTES[l.id]!.adds} | ${l.menu.map((m) => recipeById(m.r)!.name).join('、')} |`,
  );
  return `${before.slice(0, start)}## 關卡清單
順序就是解鎖順序：拿到 1★，或同一關失敗 2 次，就解鎖下一關。

| # | 關卡 | 階段 | 新增機制 | 菜色 |
|---|---|---|---|---|
${rows.join('\n')}

${before.slice(end)}`;
}

export const docName = (level: LevelDef, no: number): string =>
  `level-${String(no).padStart(2, '0')}-${level.id}.md`;
