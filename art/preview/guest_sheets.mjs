// The pictures in docs/art/customers-v1. Usage: node art/preview/guest_sheets.mjs [outDir]   (THREE_DIR = folder of three@0.170 when the CDN is out of reach; about a minute)
import { execFile } from 'node:child_process'; import { mkdir, readFile, writeFile } from 'node:fs/promises'; import { createRequire } from 'node:module'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url'; import { promisify } from 'node:util';
const { chromium } = createRequire(import.meta.url)('playwright'), here = path.dirname(fileURLToPath(import.meta.url)), root = path.resolve(here, '../..');
const out = path.resolve(process.argv[2] || path.join(root, 'docs/art/customers-v1')), tmp = path.join(root, 'art/blender/out/sheets'), run = promisify(execFile);
await mkdir(out, { recursive: true });
const shoot = async (dir, jobs, dpr = 2, query = '') => { const d = path.join(tmp, dir); await mkdir(d, { recursive: true }); await writeFile(path.join(d, 'jobs.json'), JSON.stringify(jobs)); const r = await run('node', [path.join(here, 'guest_shots.mjs'), path.join(d, 'jobs.json'), d, query], { env: { ...process.env, DPR: String(dpr) } }); const bad = r.stdout.split('\n').filter(l => l.startsWith('[page]') && !l.includes('favicon')); if (bad.length) console.log(bad.join('\n')); return { at: n => pathToFileURL(path.join(d, n + '.png')).href, log: JSON.parse(await readFile(path.join(d, 'shots.json'))) }; };
const info = JSON.parse(await readFile(path.join(root, 'assets/glb/guests/guests.json'))).guests, K = ['townie', 'bean', 'peg', 'capy'], NO = { townie: 1, bean: 2, peg: 3, capy: 4 }, num = n => Math.round(n).toLocaleString('en-US');

// ---------- one sheet per guest: front, side, back, seated
const one = { w: 620, h: 620, half: .9, d: 4, fov: 17, at: [0, .485, 0], el: 7, follow: true };
const views = k => [{ ...one, name: k + '1', guests: [{ kind: k }] }, { ...one, name: k + '2', guests: [{ kind: k, yaw: -90 }] }, { ...one, name: k + '3', guests: [{ kind: k, yaw: 180 }] },
  { ...one, name: k + '4', el: 14, at: [0, .53, 0], fov: 18, guests: [{ kind: k, sit: 1, yaw: -30 }], dining: [{ name: 'seat_round', yaw: -30 }] }];

// ---------- line-up with a player: front, back, from the game's angle
const X = [-1.46, -.72, .01, .71, 1.37], line = (name, yaw, o) => ({ name, w: 1500, h: 560, half: 2.3, d: 7, fov: 11, at: [-.09, .43, 0], el: 7, ...o, chefs: [{ wear: 'egg', x: X[0], yaw }], guests: K.map((kind, i) => ({ kind, x: X[i + 1], yaw })), marks: X.map(x => [x, 0, .1]) });
const rows = [line('front', 0, {}), line('back', 180, { h: 510, fov: 10.03, at: [-.09, .46, 0] }), line('game', 0, { h: 540, fov: 10.61, el: 50, tilt: 1, at: [-.09, .47, 0] })];

// ---------- fine and light next to each other
const pair = K.map(k => ({ ...one, name: k + 'L', w: 620, h: 560, fov: 18.2, el: 14, at: [0, .47, 0], guests: [{ kind: k, x: -.36, yaw: -22 }, { kind: k, x: .36, yaw: -22, lite: true }] }));

// ---------- the phone: level 1-3 (11 x 8) with the light models, the game's camera and the game's bubble size
const shop = JSON.parse(await readFile(path.join(root, 'assets/glb/dining/dining.json'))), door = shop.doors['alley-diner'], floors = shop.floors['alley-diner'];
const c = (x, y, o) => ({ x: (x - 5) * .75, z: (y - 3.5) * .75, ...o }), GRID = ['###E#######', '#,,,,h,,,,#', '#hth,t,hth#', '#,,,,,,,,,#', 'W.=SS.===.D', '1.........=', '2.........=', '#3=C=C=SST#'], pieces = [], NAME = { '=': 'counter', S: 'stove_pot', C: 'board', W: 'sink', D: 'plate_rack', T: 'bin', 1: 'crate_onion', 2: 'crate_mush', 3: 'crate_tomato', '#': 'corner' };
GRID.forEach((r, y) => [...r].forEach((t, x) => { const yaw = y === 7 ? 180 : x === 0 ? 90 : x === 10 ? -90 : 0; if (NAME[t]) pieces.push(c(x, y, { name: NAME[t], yaw })); }));
for (let x = 0; x < 11; x++) if (x !== 3) pieces.push(c(x, 0, { name: ['wall_window', 'wall', 'wall_shelf', 'wall'][x % 4] }));
for (const [x, y, name] of [[0, 0, 'plant_kumquat'], [6, 0, 'plant_sword'], [9, 0, 'plant_scallion'], [0, 2, 'plant_broadleaf'], [10, 2, 'plant_kumquat']]) pieces.push(c(x, y, { name, y: .44 }));
const chairs = [[1, 2, 90], [3, 2, -90], [5, 1, 0], [7, 2, 90], [9, 2, -90]], dining = [...[2, 5, 8].map(x => c(x, 2, { name: 'table_round' })), ...chairs.map(([x, y, yaw]) => c(x, y, { name: 'seat_round', yaw })),
  c(3, 0, { name: door.front }), c(3, 0, { name: door.view }), ...door.leaves.map(l => ({ name: l.node, x: -2 * .75 + l.hinge[0], z: -3.5 * .75 + l.hinge[2], yaw: l.open })),
  ...GRID.flatMap((r, y) => [...r].map((_, x) => c(x, y, { name: y < 4 ? floors.dining : floors.kitchen, venue: 'alley-diner' }))), ...[...GRID[3]].map((_, x) => c(x, 3, { name: floors.edge, venue: 'alley-diner' }))];
const kpal = { base: '#c79a6d', wall: '#f4ebdc', wainscot: '#93a7b4', wainTop: '#a9bac4', trim: '#fbf5ea', cab: '#b9c5ca', cabDoor: '#d3dbdd', top: '#cf9c63', stove: '#c9694c', bin: '#a5b4bd', binLid: '#8fa1ac', wood: '#c9945c', woodDark: '#a87545' };
const icons = await shoot('icons', ['dish_braised_pork_rice', 'dish_tomato_soup'].map(name => ({ name, w: 78, h: 78, bg: '#fffaf1', floor: false, foods: [{ name }], at: [0, .06, 0], el: 38, d: 2, fov: 9.6 })), 2);
const icon = {}; for (const n of ['dish_braised_pork_rice', 'dish_tomato_soup']) icon[n] = 'data:image/png;base64,' + (await readFile(new URL(icons.at(n)))).toString('base64');
const B = [['dish_tomato_soup', 'green', .85], ['dish_braised_pork_rice', 'yellow', .45], [], [null, 'green', 1], ['dish_tomato_soup', 'red', .18]];
const phone = (name, kinds, seats, seated, w = 667, h = 375) => ({ name, w, h, lite: true, half: 5.2, tilt: 1, venue: 'cosy', kpal, bg: '#e7e6dd', fit: { w: 11, h: 8, pad: { top: 6, right: 6, bottom: 44, left: 6 } }, base: { w: 11, h: 8, color: '#a87545' }, floor: false, pieces, dining,
  guests: [...seats.map((i, j) => c(chairs[i][0], chairs[i][1], { kind: (seated || kinds)[j % (seated || kinds).length], sit: 1, yaw: chairs[i][2] })), c(4, 1.05, { kind: kinds[0], walk: 1.1, yaw: 20 }), c(5, 3.7, { kind: kinds[1 % kinds.length], walk: 4.2, yaw: 180 })],
  chefs: [c(3.2, 5.6, { wear: 'egg', yaw: 25 }), c(7, 5.4, { wear: 'mushroom', yaw: -35, walk: 1 })], foods: [c(5, 1.9, { name: 'dish_tomato_soup', y: .4 })],
  bubbles: seats.filter(i => i !== 2).map(i => { const b = B[i];       // the far chair is eating: the game keeps bubbles 40 px from the top edge, so there one would hang over the face
     return { x: (chairs[i][0] - 5) * .75, z: (chairs[i][1] - 3.5) * .75, y: 1.16, pic: b[0] && icon[b[0]], mood: b[1], left: b[2] }; }) });
const mixed = phone('mixed', ['townie', 'bean'], [0, 1, 2, 3], ['townie', 'bean', 'capy', 'peg']), each = K.map(k => phone(k, [k], [0, 1, 2, 3, 4]));

// ---------- the bean in every colour: a row with a player, and one shop with all of them mixed (one model, colours from guests.json)
const COL = Object.keys(info.bean.colors), BX = [-1.98, -1.28, -.63, .02, .67, 1.32, 1.97], beans = (name, yaw, o) => ({ name, w: 1760, h: 440, half: 2.8, d: 7, fov: 10.2, at: [-.02, .45, 0], el: 7, ...o, chefs: [{ wear: 'egg', x: BX[0], yaw }], guests: COL.map((color, i) => ({ kind: 'bean', color, x: BX[i + 1], yaw })), marks: BX.map(x => [x, 0, .1]) });
const beanRows = [beans('front', 0, { h: 490, fov: 11.35, at: [-.02, .42, 0] }), beans('back', 180, {}), beans('game', 0, { h: 470, fov: 10.9, el: 50, tilt: 1, at: [-.02, .46, 0] })];
const party = phone('beans', ['bean'], [0, 1, 2, 3, 4]); party.guests.forEach((g, i) => { g.color = COL[[0, 1, 2, 3, 4, 5, 1][i]]; });

// ---------- the bean's eyes before and after. The old model comes out of git, so this needs that commit
const OLD = 'f0d2077'; for (const f of ['guests.glb', 'guests-lite.glb', 'guests.json']) await writeFile(path.join(root, 'art/blender/out', f.replace('guests', 'guests-old')), (await run('git', ['show', `${OLD}:assets/glb/guests/${f}`], { cwd: root, encoding: 'buffer', maxBuffer: 1e8 })).stdout);
const near = { w: 620, h: 500, half: .7, d: 3.1, el: 5, at: [0, .655, 0], fov: 12, follow: true }, sees = [{ ...near, name: 'face', guests: [{ kind: 'bean' }] }], third = { ...near, w: 412, h: 350 };
const looks = [...sees, { ...third, name: 'side', el: 8, guests: [{ kind: 'bean', color: 'sky', yaw: 35 }] }, { ...third, name: 'above', el: 50, at: [0, .60, 0], fov: 16, tilt: 1, guests: [{ kind: 'bean', color: 'taro' }] }, { ...third, name: 'shut', guests: [{ kind: 'bean', color: 'cream', blink: 1 }] }];

const [E0, E1, EP] = await Promise.all([shoot('eyes0', sees, 2, '?glb=../../art/blender/out/guests-old.glb'), shoot('eyes1', looks), shoot('eyesp', [party], 2, '?glb=../../art/blender/out/guests-old.glb')]);
const [G, L, P, P1, P2, BR] = await Promise.all([shoot('views', K.flatMap(views)), shoot('line', rows), shoot('pair', pair), shoot('phone1', [mixed, ...each, party], 1), shoot('phone2', [mixed, party], 2), shoot('beans', beanRows)]);

// ---------- put them together with captions
const css = `*{box-sizing:border-box;margin:0}body{background:#efe3d2;color:#5a3b2e;font-family:"Noto Sans TC","PingFang TC","WenQuanYi Zen Hei",sans-serif;display:inline-block}header{padding:18px 26px 4px;font-size:30px}header small{font-size:18px;color:#8a6b5a;margin-left:14px}.g{display:grid;gap:4px;padding:8px}figure{position:relative}figure img{display:block;width:100%}figcaption{position:absolute;left:18px;top:14px;font-size:21px}.tag{position:absolute;transform:translate(-50%,0);text-align:center;font-size:19px;line-height:1.35;white-space:nowrap}.tag small{font-size:15px;color:#8a6b5a}`;
const b = await chromium.launch(), save = async (file, w, body, { dpr = 2, type = 'jpeg', plain } = {}) => { const pg = await b.newPage({ viewport: { width: w, height: 400 }, deviceScaleFactor: dpr }), f = path.join(tmp, file + '.html'); await writeFile(f, `<!doctype html><meta charset="utf-8"><style>${css}${plain || ''}</style><body style="width:${w}px">${body}`); await pg.goto(pathToFileURL(f).href, { waitUntil: 'load' }); const box = await (await pg.$('body')).boundingBox(); await pg.setViewportSize({ width: w, height: Math.ceil(box.height) }); await pg.screenshot({ path: path.join(out, file), type, ...(type === 'jpeg' ? { quality: 88 } : {}) }); await pg.close(); };
const fig = (src, cap, more = '') => `<figure><img src="${src}">${cap ? `<figcaption>${cap}</figcaption>` : ''}${more}</figure>`, name = k => `${NO[k]}　${info[k].name}`;
const T = P.log, L0 = L.log.front.tris;
await Promise.all([
  ...K.map(k => save(`${NO[k]}_${k}.jpg`, 1264, `<header>${name(k)}<small>高 ${info[k].height.toFixed(2)} 公尺，精細版 ${num(T[k + 'L'].tris[0])} 面，遊戲用簡化版 ${num(T[k + 'L'].tris[1])} 面</small></header><div class="g" style="grid-template-columns:1fr 1fr">${['正面', '側面', '背面', '坐姿'].map((t, i) => fig(G.at(k + (i + 1)), t)).join('')}</div>`)),
  save('lineup.jpg', 1516, `<header>四款並排，最左邊是現有的主角<small>全部用同一個比例</small></header><div class="g">${rows.map((r, i) => fig(L.at(r.name), ['正面', '背面', '遊戲的俯視角度'][i], i ? '' : L.log.front.marks.map(([x, y], j) => `<div class="tag" style="left:${x}px;top:${y + 14}px">${j ? name(K[j - 1]) : '主角：荷包蛋'}<br><small>高 ${(j ? info[K[j - 1]].height : .95).toFixed(2)} 公尺</small></div>`).join(''))).join('')}</div>`),
  save('light.jpg', 1264, `<header>精細版和遊戲用簡化版<small>每格左邊是精細版，右邊是簡化版</small></header><div class="g" style="grid-template-columns:1fr 1fr">${K.map(k => fig(P.at(k + 'L'), name(k), `<div class="tag" style="left:25%;bottom:10px">${num(T[k + 'L'].tris[0])} 面</div><div class="tag" style="left:76%;bottom:10px">${num(T[k + 'L'].tris[1])} 面</div>`)).join('')}</div>`),
  save('bean_colors.jpg', 1776, `<header>豆豆人六種顏色，最左邊是現有的主角<small>同一個模型，只換顏色</small></header><div class="g">${beanRows.map((r, i) => fig(BR.at(r.name), ['正面', '背面', '遊戲的俯視角度'][i], i ? '' : BR.log.front.marks.map(([x, y], j) => `<div class="tag" style="left:${x}px;top:${y + 12}px">${j ? info.bean.colors[COL[j - 1]].name : '主角：荷包蛋'}</div>`).join(''))).join('')}</div>`),
  save('bean_eyes.jpg', 1264, `<header>豆豆人的眼睛，改前和改後<small>外形、大小、顏色都沒變</small></header><div class="g" style="grid-template-columns:1fr 1fr">${fig(E0.at('face'), '改前')}${fig(E1.at('face'), '改後')}</div><div class="g" style="grid-template-columns:1fr 1fr 1fr;padding-top:0">${[['side', '改後：斜側面'], ['above', '改後：遊戲的俯視角度'], ['shut', '改後：眨眼']].map(([n, t]) => fig(E1.at(n), t)).join('')}</div><header style="font-size:24px;padding-top:8px">手機遊戲的實際大小<small>左邊改前，右邊改後</small></header><div class="g" style="grid-template-columns:1fr 1fr">${[EP, P2].map(e => `<div style="height:172px;background:url(${e.at('beans')}) -24px -6px/667px auto"></div>`).join('')}</div>`),
  save('bean_phone.png', 667, `<img style="display:block;width:667px" src="${P1.at('beans')}">`, { dpr: 1, type: 'png' }),
  save('bean_phone_2x.png', 667, `<img style="display:block;width:667px" src="${P2.at('beans')}">`, { dpr: 2, type: 'png' }),
  save('phone_actual.png', 667, `<img style="display:block;width:667px" src="${P1.at('mixed')}">`, { dpr: 1, type: 'png' }),
  save('phone_2x.png', 667, `<img style="display:block;width:667px" src="${P2.at('mixed')}">`, { dpr: 2, type: 'png' }),
  save('phone_each.png', 1338, `<div class="g" style="grid-template-columns:667px 667px;padding:0">${K.map(k => fig(P1.at(k), name(k))).join('')}</div>`, { dpr: 1, type: 'png', plain: 'figcaption{left:12px;top:auto;bottom:3px;font-size:16px}' }),
]);
await b.close(); console.log('面數（精細 / 簡化）', K.map(k => `${k} ${T[k + 'L'].tris.join(' / ')}`).join('，'), '；主角精細', L0.at(-1), '；手機圖角色', P1.log.mixed.tris.join(' '));
