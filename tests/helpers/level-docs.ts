import { levelNumber, levelsOf, VENUES } from '../../src/shared/levels/index.ts';
import type { LevelDef, StationDef, VenueDef } from '../../src/shared/levels/types.ts';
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
  'first-plate': {
    adds: '拿、切、裝盤、出餐；送出第一道菜（最多等 60 秒）才開始計時',
    intent: '最短的一道菜：只切一樣。起司不用切，讓玩家學會「端著盤子去箱子拿」。',
  },
  'noodle-pot': {
    adds: '鍋子、第二道菜',
    intent: '麵下鍋後要等 10 秒，剛好夠切一份番茄，學會離開鍋子。',
  },
  'take-a-seat': {
    adds: '客人入座：點餐、送到桌邊、收小費和髒盤子，加上洗盤子',
    intent: '桌子沒收就沒有新客人。煮菜的人和跑堂的人自然分開，但廚房和座位在同一間，一個人也顧得來。',
  },
  'front-and-back': {
    adds: '廚房和用餐區分開，上下各一個出入口；會著火',
    intent: '菜都是學過的，難在動線：繞路比隔著牆傳慢，但兩條路都走得通。',
  },
  'big-tables': {
    adds: '備料和爐台隔著一道檯面，客人兩位一批',
    intent: '左邊切、右邊煮和上菜，髒盤要傳回左邊洗。單人或一側的人都斷線時，小門會打開。',
  },
  'second-room': {
    adds: '半場多開一區座位，三道菜',
    intent: '前半場五張桌子，半場在另一頭再開四張。第一區不變，玩家不用重新認路。',
  },
  'melon-refill': {
    adds: '餐檯：切好直接補，可以先補等客人來拿；不用盤子',
    intent: '只有一種菜、一格餐檯。存貨看得到，玩家很快會發現「先補滿就不用趕」。',
  },
  'hot-trays': {
    adds: '一鍋三份，整鍋端去補；兩格餐檯',
    intent: '炒一次抵切三次，但要等。兩格在同一面牆，看一眼就知道先補哪格。',
  },
  'three-trays': {
    adds: '三格消耗速度不同，炸籃和湯鍋',
    intent: '雞塊的客人占一半以上，補貨順序比手速重要。',
  },
  'round-buffet': {
    adds: '餐檯在中島，兩邊都能補；生食和熱食分兩區；會著火',
    intent: '砧板在左、炸鍋在右、平底鍋在下，補菜的人在中島兩側交會。',
  },
  'tour-bus': {
    adds: '廚房和餐檯隔開，兩條反向輸送帶；客人三位一批',
    intent: '食物從上面的帶子過去，空鍋從下面的帶子回來。下方留一條路，走過去也行，只是比較遠。',
  },
  'lunch-to-dinner': {
    adds: '半場換菜：白飯換成炒蘑菇',
    intent: '30 秒前預告，太晚還在煮飯就白做了。換菜時等飯的客人會改點蘑菇並重新算耐心，不會被扣分。',
  },
  'stacked-sandwich': {
    adds: '三樣料疊一盤；送出第一道菜（最多等 60 秒）才開始計時',
    intent: '只有生菜要切，麵包和起司端著盤子去拿，步驟短、節奏快。',
  },
  'grill-and-fryer': {
    adds: '煎檯和炸籃同時顧',
    intent: '兩道菜各用一種鍋具，都要 10 秒，第一次要同時記得兩邊。',
  },
  'combo-meal': {
    adds: '套餐：主餐、薯條、飲料湊齊才能出；要洗盤子',
    intent: '一盤四樣。適合一人專門組裝，其他人供料。',
  },
  'eat-in-take-out': {
    adds: '兩個窗口：內用在右上、外帶在左下；會著火',
    intent: '每三位客人有一位外帶。送錯窗口不收，出餐前要看一眼單子。',
  },
  'after-school': {
    adds: '中間一道組裝檯分開兩邊；客人三位一批',
    intent: '左邊煎炸和洗盤，右邊放麵包、飲料再出餐，盤子在兩邊之間來回傳。',
  },
  'new-window': {
    adds: '半場加開外帶窗口，主打餐換成酥雞堡',
    intent: '前半場只有一個窗口，後半場兩頭跑，炸籃也從一種變兩種。已經在等的肉排堡套餐還是可以出。',
  },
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
  const item = def.item
    ? (INGREDIENTS[def.item as IngredientId]?.name ?? recipeById(def.item)?.name ?? def.item)
    : '';
  const moving = (def.mover ? '（會移動）' : '') + (def.late ? '（半場才開放）' : '');
  const stoves: Record<string, string> = { pot: '爐子＋湯鍋', pan: '爐子＋平底鍋', fry: '炸籃' };
  const names: Record<StationDef['kind'], string> = {
    counter: '檯面',
    box: `食材箱：${item}`,
    board: '砧板',
    stove: stoves[def.item ?? 'pot']!,
    plates: '乾淨盤架',
    return: '髒盤回收處',
    sink: '水槽',
    serve: item ? `餐檯：${item}` : def.tag ? (def.tag === 'in' ? '內用窗口' : '外帶窗口') : '出餐口',
    table: '桌子',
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
      return ware ? `${{ pot: '煮', pan: '煎', fry: '炸' }[ware]}（${list}）` : list;
    })
    .join('、');
}

export function levelDoc(level: LevelDef): string {
  const venue = VENUES.find((v) => v.id === level.venue)!;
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
  return `# ${venue.name} ${levelNumber(level)}：${level.name}

> 摘要：${level.blurb}。新增機制：${note.adds}。1–4 人。
> 這份文件由關卡資料自動產生（\`npm run docs:levels\`），請改 \`src/shared/levels/${level.venue}.ts\`，不要直接改這裡。

- 狀態：測試中（機器人試玩過，還沒有真人試玩）
- 編號：\`${level.id}\`
- 難度階段：${TIER_NAMES[level.tier]}
- 時間：${Math.floor(level.seconds / 60)}:${String(level.seconds % 60).padStart(2, '0')}
- 洗盤子：${level.dirty ? '要' : '不用'}；著火：${level.fire ? '會' : '不會'}；一鍋 ${level.batch ?? 1} 份；客人${level.burst ? `每 ${level.burst} 位一批` : '一位一位來'}

## 食譜
| 菜 | 做法 | 菜價 | W | 耐心 | 出現比重 |
|---|---|---|---|---|---|
${level.menu
  .map(
    (m) =>
      `| ${recipeById(m.r)!.name} | ${steps(m.r)} | ${priceOfId(m.r)} | ${m.w} 秒 | ${Math.round(patienceSeconds(m.w, level))} 秒 | ${m.share === 0 ? '半場後' : (m.share ?? 1)} |`,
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

/** README 裡從「關卡清單」到「關卡檔案範本」之間由這裡產生，其餘手寫 */
export function levelIndex(before: string): string {
  const start = before.indexOf('## 關卡清單');
  const end = before.indexOf('## 關卡檔案範本');
  const table = (venue: VenueDef) => `### ${venue.name}
${venue.blurb}。

| # | 關卡 | 階段 | 新增機制 | 菜色 |
|---|---|---|---|---|
${levelsOf(venue.id)
  .map(
    (l, i) =>
      `| ${i + 1} | [${l.name}](${docName(l)}) | ${TIER_NAMES[l.tier]} | ${NOTES[l.id]!.adds} | ${l.menu.map((m) => recipeById(m.r)!.name).join('、')} |`,
  )
  .join('\n')}
`;
  return `${before.slice(0, start)}## 關卡清單
每個場地的第 1 關一開始就能玩；拿到 1★，或同一關失敗 2 次，就解鎖同場地的下一關。

${VENUES.map(table).join('\n')}
${before.slice(end)}`;
}

export const docName = (level: LevelDef): string =>
  `${level.venue}-${String(levelNumber(level)).padStart(2, '0')}-${level.id}.md`;
