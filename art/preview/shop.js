// Shops, empty or busy, through the lens of the game. window.shot({...}) draws one frame; driven by shop_shots.mjs. Not game code.
// Opened by hand:  shop.html?shop=4-1&lite=1&empty=1
import * as THREE from 'three';
import { makeStage, loadChefs, loadKitchen, loadFoods, Chef } from './chefs.js';
import { SCENES as ONE } from './shop_scenes.js';
import { SCENES as TWO } from './shop_scenes_late.js';

const G = '../../assets/glb/', T = .75, TOP = .52, HIP = .12, SCENES = { ...ONE, ...TWO }, LATE = Object.keys(TWO);      // LATE = levels with two screens, each in a file of its own (shop_zones.py)
const json = async u => (await fetch(u)).json();
const st = makeStage(document.getElementById('c'));
const [parts, pals, shops, dining, kitInfo] = await Promise.all([loadChefs(G + 'characters/dolls.glb'), json(G + 'characters/dolls.json'), json(G + 'shops/shops.json'), json(G + 'dining/dining.json'), json(G + 'manifest.json')]);
const late = {}; await Promise.all(LATE.map(async id => { try { late[id] = await json(`${G}shops/${id}.json`); shops.shops[id] = late[id].shops[id]; } catch { console.warn('not built yet', id); } }));
const crowd = await (async () => { try { const book = (await json('../blender/out/guests/guests.json')).guests.bean; return { book, parts: (await loadChefs('../blender/out/guests/guests-lite.glb')).filter(p => p.var === 'bean') }; } catch { return null; } })();      // the guests of the game, only for the pictures: they live on another branch, see shop_scenes.js
const meta = id => late[id] || shops, big = await (async () => { try { return await json(G + 'shops/tables.json'); } catch { return null; } })();
const kitSlots = kitInfo.files['kitchen/kitchen-kit.glb'].slots, kitBase = kitInfo.files['kitchen/kitchen-kit.glb'].venues.cosy.pal;
const bc = document.createElement('canvas'); bc.width = bc.height = 128; const bx = bc.getContext('2d'), gr = bx.createRadialGradient(64, 64, 5, 64, 64, 63);
gr.addColorStop(0, 'rgba(110,64,44,.46)'); gr.addColorStop(.45, 'rgba(110,64,44,.24)'); gr.addColorStop(1, 'rgba(110,64,44,0)'); bx.fillStyle = gr; bx.fillRect(0, 0, 128, 128);
const blobMat = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(bc), transparent: true, depthWrite: false }), blobGeo = new THREE.PlaneGeometry(.74, .66).rotateX(-Math.PI / 2);

// ---- the lens of the game: src/client/play/model/view.ts on claude/tender-lamport-1txivh
const PITCH = 50 * Math.PI / 180, FOV = 30, BACK = .29;
export function gameView(w, h, cols, rows, u = Math.min(h / 375, 1.6), safe = { left: 0, right: 0, bottom: 0 }, snug = false, stands = 0) {
  safe ??= { left: 0, right: 0, bottom: 0 }; const low = h < 350, gap = low ? 3 : 5 * u, wall = stands ? (low ? (rows > 6 ? 0 : .62) : rows > 7 ? .42 : .95) : low ? .62 : .95, pad = { top: gap, right: safe.right + 5 * u, left: safe.left + 5 * u, bottom: safe.bottom + Math.max(48 * u, 44) + gap };
  const f = h / 2 / Math.tan(FOV * Math.PI / 360), [hx, hz] = [cols * T / 2, rows * T / 2], S = Math.sin(PITCH), C = Math.cos(PITCH);
  const pts = [-hx, hx].flatMap(x => [[x, 0, hz], [x, TOP, hz], [x, 0, -hz], [x, TOP, -hz], [x, wall, -hz - BACK]]).filter(([, y, z]) => !snug || y > 0 || z < 0);
  if (stands) for (const x of [-hx, hx]) pts.push([x, .9, hz + T / 2], [x, .42, hz + T / 2]);                    // guests who stand in front of the shop (fitKitchen, roughly)
  const box = d => { const q = pts.map(([x, y, z]) => { const dy = y - d * S, dz = z - d * C, k = f / (-dy * S - dz * C); return [w / 2 + k * x, h / 2 - k * (dy * C - dz * S)]; }), X = q.map(p => p[0]), Y = q.map(p => p[1]); return [Math.min(...X), Math.max(...X), Math.min(...Y), Math.max(...Y)]; };
  let a = 4, b = 200; const fw = w - pad.left - pad.right, fh = h - pad.top - pad.bottom;
  for (let i = 0; i < 40; i++) { const m = (a + b) / 2, r = box(m); if (r[1] - r[0] <= fw && r[3] - r[2] <= fh) b = m; else a = m; }
  const r = box(b); return { d: b, shift: [pad.left + fw / 2 - (r[0] + r[1]) / 2, pad.top + fh / 2 - (r[2] + r[3]) / 2] };
}

// ---- one shop: walls and counters, floor tiles, door
const cache = {}, once = (k, f) => cache[k] ??= f();
const venueOf = (meta, v) => ({ ...meta, palette: { ...meta.palette, ...meta.venues[v] } });
const colours = id => { const v = venueOf(meta(id), shops.shops[id].venue); return { ...v, palette: { ...v.palette, ...shops.shops[id].palette } }; };          // venue, then this shop's own
const trial = {}, shopLib = (id, lite) => once('shop' + id + lite, () => loadFoods(trial[id] || `${G}shops/${late[id] ? id : 'shops'}${lite ? '-lite' : ''}.glb`, colours(id)));      // trial = a quick build that is not in assets yet: shot({ trial: 1 }) takes out/t<id>-lite.glb
const dress = id => { const v = venueOf(dining, shops.shops[id].venue); return { ...v, palette: { ...v.palette, ...shops.shops[id].hall } }; };           // the floor and the furniture may have colours of their own in a level
const hallLib = (id, lite) => once('hall' + id + lite, async () => ({ ...await loadFoods(`${G}dining/dining${lite ? '-lite' : ''}.glb`, dress(id)), ...(big && await loadFoods(`${G}shops/tables${lite ? '-lite' : ''}.glb`, { ...dress(id), slots: big.slots, blend: big.blend, gloss: big.gloss })) }));
const glassMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .12, transparent: true, opacity: .20, depthWrite: false });
const shadeMat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, vertexShader: 'attribute float fade; varying float a; void main(){ a = 1. - fade; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying float a; void main(){ gl_FragColor = vec4(.34, .20, .13, a * a * .34); }' });
const count = o => { let n = 0; o.traverse(m => { if (m.isMesh && m.visible) n += (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3; }); return Math.round(n); };

const mats = s => { const [a, b] = s.zones.map(z => z.rect), side = a[0] !== b[0], q = side ? b[0] : b[1]; return Array.from({ length: s.cells[side ? 1 : 0] }, (_, i) => side ? [q, i] : [i, q]).filter(([x, z]) => '.,'.includes(s.map[z][x])); };
async function shell(id, o, group) {
  const s = shops.shops[id], Z = s.zones?.[o.zone || 0], N = Z?.node || `shop_${id}`, lib = await shopLib(id, !!o.lite), hall = await hallLib(id, !!o.lite), tris = {};
  const add = (m, k) => { group.add(m); tris[k] = (tris[k] || 0) + count(m); return m; };
  add(lib[N].clone(), 'inside');
  add(lib[`${N}_walls`].clone(), 'walls').castShadow = false;        // high walls all round: a real shadow would darken half the room, `_shade` holds the soft one at their foot
  if (!o.noOut) add(lib[`${N}_out`].clone(), 'outside');
  const g = add(lib[`${N}_glass`].clone(), 'glass'); g.material = glassMat; g.castShadow = g.receiveShadow = false; g.renderOrder = 2;
  const sh = lib[`${N}_shade`].clone(); if (!sh.geometry.attributes.fade) { // how far the shadow has faded = the first number of COLOR_0, read back out of the shaded colour
    const c = sh.geometry.attributes.color, k = new THREE.Color(colours(id).palette.kick).r; sh.geometry.setAttribute('fade', new THREE.BufferAttribute(Float32Array.from({ length: c.count }, (_, i) => (c.getX(i) / k - .68) / .32), 1)); }
  sh.material = shadeMat; sh.castShadow = sh.receiveShadow = false; sh.renderOrder = 1; add(sh, 'shade');
  const by = {}; for (const [n, x, z, yaw] of (Z || s).floor) (by[n] ??= []).push([x, z, yaw]);
  for (const [n, list] of Object.entries(by)) { const m = new THREE.InstancedMesh(hall[n].geometry, hall[n].material, list.length); m.receiveShadow = true;
    list.forEach(([x, z, yaw], i) => m.setMatrixAt(i, new THREE.Matrix4().makeRotationY(yaw * Math.PI / 180).setPosition(x, 0, z))); m.frustumCulled = false; group.add(m); tris.floor = (tris.floor || 0) + list.length * count(hall[n]); }
  if (s.zones) for (const [x, z] of mats(s)) { const m = new THREE.Mesh(new THREE.BoxGeometry(.62, .024, .62), new THREE.MeshStandardMaterial({ color: '#d9a877', roughness: .9 })); m.position.set((x + .5 - s.cells[0] / 2) * T, .012, (z + .5 - s.cells[1] / 2) * T); m.receiveShadow = true; group.add(m); }   // drawn by the game: doorMat()
  if (!s.door || (s.zones && s.door.zone !== (o.zone || 0))) return tris;
  const D = dining.doors[s.door.venue || s.venue], door = new THREE.Group(); door.position.set((s.door.cell[0] + .5 - s.cells[0] / 2) * T, 0, (s.door.cell[1] + .5 - s.cells[1] / 2) * T); door.rotation.y = (s.door.yaw || 0) * Math.PI / 180; door.add(hall[D.front].clone());
  for (const l of D.leaves) { const leaf = hall[l.node].clone(); leaf.position.set(...l.hinge); leaf.rotation.y = (o.open || 0) * l.open * Math.PI / 180; door.add(leaf); }
  if (o.open) { const view = hall[D.view].clone(); view.material = new THREE.MeshBasicMaterial({ vertexColors: true }); view.castShadow = false; door.add(view); }
  add(door, 'door');
  return tris;
}
// ---- what the other files bring: machines, tables, food, people
const above = m => { const g = m.geometry, p = g.attributes.position, ix = g.index.array, keep = []; for (let i = 0; i < ix.length; i += 3) { const y = [0, 1, 2].map(k => p.getY(ix[i + k])); if (Math.min(...y) >= .5185 && Math.max(...y) > .525) keep.push(ix[i], ix[i + 1], ix[i + 2]); }
  const h = g.clone(); h.setIndex(keep); const q = new THREE.Mesh(h, m.material); q.castShadow = q.receiveShadow = true; return q; };
const lit = hex => { const c = new THREE.Color(hex); return '#' + new THREE.Color().setRGB(...['r', 'g', 'b'].map(k => Math.min(1, c[k] / .72))).getHexString(); };
function guest(p, tint, x, z, k, group) {                                                    // k = how big; a guest who sits keeps the hips on the seat
  const { book: B, parts: P } = crowd, pal = { ...B.palette, ...B.colors[tint]?.palette }, ch = new Chef(P, { guest: 'bean', outfit: 'bean', eyes: 'bean' }, () => pal, () => B.gloss, { bean: B.stride }, { bean: B.lift }), a = (p.yaw || 0) * Math.PI / 180, hip = HIP;
  if (p.walk !== undefined) ch.pose(1, p.walk); else ch.pose(0, 0);
  if (p.sit) { const [l, m] = [B.sit.leg, B.sit.arm]; for (const q of [ch.j.legL, ch.j.legR]) { q.position.y += l[1]; q.position.z -= l[2]; q.rotation.set(l[0], 0, 0); } ch.j.armL.rotation.set(m[0], m[1], m[2]); ch.j.armR.rotation.set(m[0], -m[1], -m[2]); }
  const y = p.sit ? B.sit.lift + (1 - k) * hip : 0, f = p.sit ? B.sit.fwd : 0, b = new THREE.Mesh(blobGeo, blobMat);
  ch.root.position.set(x + Math.sin(a) * f, y, z + Math.cos(a) * f); ch.root.rotation.y = a; ch.root.scale.setScalar(k); b.position.y = (.004 - y) / k; ch.root.add(b); group.add(ch.root); return ch.triangles;
}
async function fill(id, o, group, chefs) {
  const s = shops.shops[id], sc = SCENES[id], [W, H] = s.cells, X = c => (c + .5 - W / 2) * T, Z = c => (c + .5 - H / 2) * T, tris = {};
  const add = (m, k, x, y, z, yaw = 0, scale = 1) => { m.position.set(x, y, z); m.rotation.y = yaw * Math.PI / 180; m.scale.setScalar(scale); group.add(m); tris[k] = (tris[k] || 0) + count(m); };
  const thin = o.kit ? o.kit === 'lite' : !!o.lite, kit = await once('kit' + id + thin, () => loadKitchen(`${G}kitchen/kitchen-kit${thin ? '-lite' : ''}.glb`,       // o.kit = 'fine' or 'lite': other machines than the shop, to compare
    kitSlots, { ...kitBase, ...Object.fromEntries(Object.entries(sc.kit || {}).map(([k, v]) => [k, lit(v)])) }));
  const hall = await hallLib(id, !!o.lite), food = await once('food' + !!o.lite, async () => loadFoods(`${G}ingredients/foods${o.lite ? '-lite' : ''}.glb`, await json(G + 'ingredients/foods.json'))), fillers = await once('fillers' + s.venue + !!late[id], async () => { const c = venueOf(shops, late[id] ? 'corner-pizza' : s.venue); return { ...await loadFoods(`${G}shops/fillers.glb`, c), ...(late[id] && await loadFoods(`${G}shops/fillers-2.glb`, c)) }; });
  const seen = (c, r) => { if (!s.zones) return true; const [x, y, a, b] = s.zones[o.zone || 0].rect; return o.all || (c >= x - 1.6 && c < x + a + 1.6 && r >= y - (o.zone && y ? 4 : 1) && r < y + b + 2.5); };
  if (o.machines !== false) for (const [n, c, r, yaw = 0, whole] of sc.machines) if (seen(c, r)) kit[n] || console.error('no model', n, Object.keys(kit).join()), add(whole ? kit[n].clone() : above(kit[n]), 'machines', X(c), 0, Z(r), yaw);
  if (o.tables !== false) for (const [n, c, r, yaw = 0] of sc.tables) if (seen(c, r)) add((hall[n] || console.error('no model', n)).clone(), 'tables', X(c), 0, Z(r), yaw);
  if (o.empty) return tris;
  for (const [n, c, r, y = TOP, yaw = 0, scale = 1, dx = 0, dz = 0] of sc.food) if (seen(c, r)) add((food[n] || fillers[n] || console.error('no model', n)).clone(), 'food', X(c) + dx, y, Z(r) + dz, yaw, scale);
  for (const p of sc.people) {
    if (!seen(...p.at)) continue;
    const [kind, tint] = p.who.split(':'); if (kind === 'bean' && crowd) { tris.people = (tris.people || 0) + guest(p, tint, X(p.at[0]), Z(p.at[1]), sc.size || 1, group); continue; }
    if (kind === 'bean') p.who = tint === 'sky' || tint === 'mint' ? 'sprout' : tint === 'butter' ? 'egg' : 'tomato';
    const wear = { hat: p.who, hair: p.who, eyes: p.who, mouth: p.who, outfit: p.who, acc: p.who }, ch = new Chef(parts, wear, q => ({ ...pals.palettes[wear.hair], ...pals.palettes[q.cat === 'base' ? wear.eyes : q.var] }), q => pals.gloss?.[q.var], pals.stride, pals.lift);
    ch.root.position.set(X(p.at[0]), 0, Z(p.at[1])); ch.root.rotation.y = (p.yaw || 0) * Math.PI / 180; if (p.walk !== undefined) ch.pose(1, p.walk); else ch.pose(0, 0);
    if (p.sit) { ch.root.position.y = .105; ch.j.legL.rotation.x = ch.j.legR.rotation.x = -1.32; ch.j.armL.rotation.set(-.75, 0, .10); ch.j.armR.rotation.set(-.75, 0, -.10); }
    const b = new THREE.Mesh(blobGeo, blobMat); b.position.y = .004 - ch.root.position.y; ch.root.add(b); group.add(ch.root); chefs.push(ch); if (sc.size) { ch.root.scale.setScalar(sc.size); if (p.sit) ch.root.position.y += (1 - sc.size) * HIP; b.position.y = (.004 - ch.root.position.y) / sc.size; } tris.people = (tris.people || 0) + ch.triangles;
  }
  return tris;
}
const ICON = {
  bento: '<svg width="26" height="24" viewBox="0 0 26 24"><rect x="1.500" y="4" width="23" height="16" rx="3" fill="#c9553c"/><rect x="4" y="6.500" width="9" height="11" rx="1.200" fill="#fffaf0"/><circle cx="8.500" cy="12" r="1.900" fill="#c9553c"/><rect x="14.300" y="6.500" width="7.700" height="5" rx="1.200" fill="#6f9a58"/><rect x="14.300" y="12.700" width="7.700" height="4.800" rx="1.200" fill="#eab54c"/></svg>',
  noodle: '<svg width="24" height="24" viewBox="0 0 24 24"><path d="M15 2L12 11M19 3l-5 8" stroke="#8a5a3c" stroke-width="1.400" stroke-linecap="round"/><path d="M4 11c1-4 4-3 5-1 1-4 5-3 6 0 2-2 4-1 5 1z" fill="#f2d79a" stroke="#c9a45e" stroke-width=".7"/><path d="M2 11h20c0 6-3.500 9-6 10H8c-2.500-1-6-4-6-10z" fill="#c9553c"/><path d="M3 14h18" stroke="#fff6e6" stroke-width="1.300"/></svg>',
  greens: '<svg width="24" height="24" viewBox="0 0 24 24"><ellipse cx="12" cy="16" rx="11" ry="6" fill="#f7f0e0" stroke="#c7b18c" stroke-width=".8"/><path d="M5 15c-1-5 2-8 5-8 1 3 0 7-3 9zM11 15c-2-5 0-10 3-11 3 3 3 8 0 11zM15 16c0-4 2-7 5-7 1 3-1 7-3 8z" fill="#6f9a58"/><path d="M7 14l2-5M13.500 14l.5-7M17 15l2-4" stroke="#dfeac4" stroke-width="1"/></svg>',
  rice: '<svg width="24" height="24" viewBox="0 0 24 24"><path d="M4 12c0-5 4-8 8-8s8 3 8 8z" fill="#fffaf0" stroke="#dccfae" stroke-width=".7"/><path d="M6 9c2-4 9-5 12 0-2 2-4 0-6 1.500C10 9 8 11 6 9z" fill="#8a4a2c"/><path d="M2 12h20c0 6-3.500 8-6 9H8c-2.500-1-6-3-6-9z" fill="#6f91a5"/></svg>',
  ice: '<svg width="20" height="24" viewBox="0 0 20 24"><path d="M4 12h12l-1.500 9.500a1.500 1.500 0 0 1-1.500 1.300H7a1.500 1.500 0 0 1-1.500-1.300z" fill="#e7c58a" stroke="#b98a4c" stroke-width=".7"/><circle cx="7" cy="9.500" r="4.600" fill="#f1a7a0"/><circle cx="13" cy="9.500" r="4.600" fill="#fff6e6" stroke="#dccfae" stroke-width=".6"/><circle cx="10" cy="5.500" r="4.400" fill="#a9cfa2"/></svg>',
  cola: '<svg width="20" height="24" viewBox="0 0 20 24"><path d="M12 7l2-6h4" fill="none" stroke="#c9553c" stroke-width="1.8" stroke-linecap="round"/><path d="M3 7h14l-1.6 14.4a1.6 1.6 0 0 1-1.6 1.4H6.200a1.600 1.600 0 0 1-1.600-1.400z" fill="#c9553c"/><path d="M3.700 12.500h12.600l-.5 4.600H4.200z" fill="#fff6e6"/><rect x="2" y="5.400" width="16" height="2.800" rx="1.400" fill="#f4ead6" stroke="#b99d78" stroke-width=".6"/></svg>',
  salad: '<svg width="24" height="24" viewBox="0 0 24 24"><ellipse cx="12" cy="15" rx="11" ry="7" fill="#f7f0e0" stroke="#c7b18c" stroke-width=".8"/><circle cx="6.800" cy="12.500" r="3.800" fill="#d2563f"/><circle cx="11" cy="10.800" r="3.800" fill="#fffaf0" stroke="#dccfae" stroke-width=".6"/><circle cx="15.200" cy="11.200" r="3.800" fill="#d2563f"/><circle cx="18.200" cy="13.800" r="3.200" fill="#fffaf0" stroke="#dccfae" stroke-width=".6"/><path d="M12 16c-3-1-4-4-2-6 3 1 4 4 2 6z" fill="#6f9a58"/></svg>',
  shrimp: '<svg width="24" height="24" viewBox="0 0 24 24"><path d="M18 5C9 2 3 7 4 13c.8 5 6 7.500 11 6l-1-4c-3 .8-5.500-.2-5.800-2.400C7.900 10 11 8.500 16 9.500z" fill="#d08a42"/><path d="M15 19l5 2.500-1.200-4zM14.600 16l5.600-1-3 3z" fill="#d9705a"/></svg>',
  pizza: '<svg width="24" height="24" viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill="#d29a55"/><circle cx="12" cy="12" r="8.6" fill="#f2c867"/><g fill="#c9553c"><circle cx="8" cy="9" r="2"/><circle cx="15.5" cy="8.5" r="2"/><circle cx="12" cy="15.5" r="2"/></g></svg>',
  fries: '<svg width="24" height="24" viewBox="0 0 24 24"><g fill="#eab54c" stroke="#b98432" stroke-width=".8"><rect x="6" y="3" width="3" height="12" transform="rotate(-8 7 9)"/><rect x="10.4" y="2" width="3" height="13"/><rect x="15" y="3" width="3" height="12" transform="rotate(8 16 9)"/></g><path d="M4 11h16l-2 11H6z" fill="#7fa3b5"/></svg>',
  chicken: '<svg width="24" height="24" viewBox="0 0 24 24"><path d="M15 14l5 5" stroke="#f4ead6" stroke-width="3.4" stroke-linecap="round"/><path d="M4 6c3-5 11-3 13 3 1 3 0 6-3 7-6 2-13-4-10-10z" fill="#c78438"/></svg>' };
let room = null;
window.shot = async o => {
  if (o.trial && !trial[o.shop]) { trial[o.shop] = `../blender/out/t${o.shop}-lite.glb`; shops.shops[o.shop] = (await json(`../blender/out/t${o.shop}.json`)).shops[o.shop]; }
  const w = o.w || 852, h = o.h || 393, id = o.shop, s = shops.shops[id], cam = st.camera, chefs = [];
  room?.removeFromParent(); room = new THREE.Group(); st.scene.add(room);
  if (o.piece) { // one machine of the kitchen kit alone on a plain floor, in the colours of this shop
    const pal = Object.fromEntries(Object.entries(SCENES[id].kit || {}).map(([k, v]) => [k, lit(v)])), kit = await once('kit' + id + (o.kit === 'lite'), () => loadKitchen(`${G}kitchen/kitchen-kit${o.kit === 'lite' ? '-lite' : ''}.glb`, kitSlots, { ...kitBase, ...pal }));
    const m = kit[o.piece].clone(), flat = new THREE.Mesh(new THREE.PlaneGeometry(20, 20).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#efe3d2', roughness: .8 })); m.rotation.y = (o.yaw || 0) * Math.PI / 180; flat.receiveShadow = true; room.add(m, flat); }
  const tris = o.piece ? { piece: count(room.children[0]) } : await shell(id, o, room); if (!o.bare && !o.piece) Object.assign(tris, await fill(id, o, room, chefs));
  Object.assign(st.sun.shadow.camera, { left: -8, right: 8, top: 6.5, bottom: -6.5, near: .5, far: 24 }); st.sun.shadow.camera.updateProjectionMatrix(); const px = o.shadow || 2048; if (st.sun.shadow.mapSize.x !== px) { st.sun.shadow.mapSize.set(px, px); st.sun.shadow.map?.dispose(); st.sun.shadow.map = null; }
  st.sun.shadow.bias = -.0004; st.sun.shadow.normalBias = .018; st.sun.shadow.radius = 4;
  const mid = s.zones ? (([x, y, a, b]) => [(x + a / 2 - s.cells[0] / 2) * T, (y + b / 2 - s.cells[1] / 2) * T])(s.zones[o.zone || 0].rect) : [0, 0];
  st.sun.position.set(-3.2 + mid[0], 7.5, 4.6 + mid[1]); st.sun.target.position.set(mid[0], 0, mid[1]); st.scene.add(st.sun.target); st.sun.target.updateMatrixWorld(); st.scene.background = new THREE.Color(o.bg || (s.venue === 'bay-buffet' ? '#5b95a4' : '#8f9f76'));
  st.renderer.setSize(w, h); cam.aspect = w / h; cam.near = 1; cam.far = 60; cam.clearViewOffset();
  if (o.at) { const [az, el, d] = [(o.az || 0) * Math.PI / 180, (o.el ?? 50) * Math.PI / 180, o.d || 6]; cam.fov = o.fov || 24; cam.position.set(o.at[0] + d * Math.sin(az) * Math.cos(el), o.at[1] + d * Math.sin(el), o.at[2] + d * Math.cos(az) * Math.cos(el)); cam.lookAt(...o.at); if (o.top) { cam.up.set(0, 0, -1); cam.lookAt(...o.at); cam.up.set(0, 1, 0); } }
  else { const R = s.zones?.[o.zone || 0].rect || [0, 0, ...s.cells], ox = (R[0] + R[2] / 2 - s.cells[0] / 2) * T, oz = (R[1] + R[3] / 2 - s.cells[1] / 2) * T, v = gameView(w, h, R[2], R[3], o.u, o.safe, o.snug ?? !!s.zones, SCENES[id].stands && o.zone);
    cam.fov = FOV; cam.position.set(ox, v.d * Math.sin(PITCH), oz + v.d * Math.cos(PITCH)); cam.lookAt(ox, 0, oz); cam.setViewOffset(w, h, -v.shift[0], -v.shift[1], w, h); }
  cam.updateProjectionMatrix(); st.renderer.render(st.scene, cam); tris.calls = st.renderer.info.render.calls;
  document.querySelectorAll('.b').forEach(e => e.remove());
  if (o.bubbles) for (const p of SCENES[id].people.filter(p => p.order && (!s.zones || (([x, y, a, b]) => p.at[0] >= x && p.at[0] < x + a && p.at[1] >= y && p.at[1] < y + b + (SCENES[id].stands && o.zone ? 1 : 0))(s.zones[o.zone || 0].rect)))) { // where the game would draw an order: over the head, always on top of the picture
    const v = new THREE.Vector3((p.at[0] + .5 - s.cells[0] / 2) * T, 1.18 * (SCENES[id].size || 1), (p.at[1] + .5 - s.cells[1] / 2) * T).project(cam), e = document.createElement('div'); e.className = 'b'; e.style.left = (v.x + 1) / 2 * w + 'px'; e.style.top = (1 - v.y) / 2 * h - 5 + 'px'; e.innerHTML = [p.order].flat().map(k => ICON[k]).join(''); document.body.append(e); }
  return tris;
};
const q = new URLSearchParams(location.search); if (q.get('shop')) { const go = () => window.shot({ shop: q.get('shop'), lite: q.has('lite'), empty: q.has('empty'), zone: Number(q.get('zone') || 0), bare: q.has('bare'), w: innerWidth, h: innerHeight }); addEventListener('resize', go); go(); }
window.ready = true;
