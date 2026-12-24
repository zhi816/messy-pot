// Shops, empty or busy, through the lens of the game. window.shot({...}) draws one frame; driven by shop_shots.mjs. Not game code.
// Opened by hand:  shop.html?shop=4-1&lite=1&empty=1
import * as THREE from 'three';
import { makeStage, loadChefs, loadKitchen, loadFoods, Chef } from './chefs.js';
import { SCENES } from './shop_scenes.js';

const G = '../../assets/glb/', T = .75, TOP = .52, HIP = .12;
const json = async u => (await fetch(u)).json();
const st = makeStage(document.getElementById('c'));
const [parts, pals, shops, dining, kitInfo] = await Promise.all([loadChefs(G + 'characters/dolls.glb'), json(G + 'characters/dolls.json'), json(G + 'shops/shops.json'), json(G + 'dining/dining.json'), json(G + 'manifest.json')]);
const kitSlots = kitInfo.files['kitchen/kitchen-kit.glb'].slots, kitBase = kitInfo.files['kitchen/kitchen-kit.glb'].venues.cosy.pal;
const bc = document.createElement('canvas'); bc.width = bc.height = 128; const bx = bc.getContext('2d'), gr = bx.createRadialGradient(64, 64, 5, 64, 64, 63);
gr.addColorStop(0, 'rgba(110,64,44,.46)'); gr.addColorStop(.45, 'rgba(110,64,44,.24)'); gr.addColorStop(1, 'rgba(110,64,44,0)'); bx.fillStyle = gr; bx.fillRect(0, 0, 128, 128);
const blobMat = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(bc), transparent: true, depthWrite: false }), blobGeo = new THREE.PlaneGeometry(.74, .66).rotateX(-Math.PI / 2);

// ---- the lens of the game: src/client/play/model/view.ts on claude/tender-lamport-1txivh
const PITCH = 50 * Math.PI / 180, FOV = 30, BACK = .29;
export function gameView(w, h, cols, rows, u = Math.min(h / 375, 1.6), safe = { left: 0, right: 0, bottom: 0 }) {
  const low = h < 350, gap = low ? 3 : 5 * u, wall = low ? .62 : .95, pad = { top: gap, right: safe.right + 5 * u, left: safe.left + 5 * u, bottom: safe.bottom + Math.max(48 * u, 44) + gap };
  const f = h / 2 / Math.tan(FOV * Math.PI / 360), [hx, hz] = [cols * T / 2, rows * T / 2], S = Math.sin(PITCH), C = Math.cos(PITCH);
  const pts = [-hx, hx].flatMap(x => [[x, 0, hz], [x, TOP, hz], [x, 0, -hz], [x, TOP, -hz], [x, wall, -hz - BACK]]);
  const box = d => { const q = pts.map(([x, y, z]) => { const dy = y - d * S, dz = z - d * C, k = f / (-dy * S - dz * C); return [w / 2 + k * x, h / 2 - k * (dy * C - dz * S)]; }), X = q.map(p => p[0]), Y = q.map(p => p[1]); return [Math.min(...X), Math.max(...X), Math.min(...Y), Math.max(...Y)]; };
  let a = 4, b = 200; const fw = w - pad.left - pad.right, fh = h - pad.top - pad.bottom;
  for (let i = 0; i < 40; i++) { const m = (a + b) / 2, r = box(m); if (r[1] - r[0] <= fw && r[3] - r[2] <= fh) b = m; else a = m; }
  const r = box(b); return { d: b, shift: [pad.left + fw / 2 - (r[0] + r[1]) / 2, pad.top + fh / 2 - (r[2] + r[3]) / 2] };
}

// ---- one shop: walls and counters, floor tiles, door
const cache = {}, once = (k, f) => cache[k] ??= f();
const venueOf = (meta, v) => ({ ...meta, palette: { ...meta.palette, ...meta.venues[v] } });
const colours = id => { const v = venueOf(shops, shops.shops[id].venue); return { ...v, palette: { ...v.palette, ...shops.shops[id].palette } }; };          // venue, then this shop's own
const shopLib = (id, lite) => once('shop' + id + lite, () => loadFoods(`${G}shops/shops${lite ? '-lite' : ''}.glb`, colours(id)));
const hallLib = (v, lite) => once('hall' + v + lite, () => loadFoods(`${G}dining/dining${lite ? '-lite' : ''}.glb`, venueOf(dining, v)));
const glassMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .12, transparent: true, opacity: .20, depthWrite: false });
const shadeMat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, vertexShader: 'attribute float fade; varying float a; void main(){ a = 1. - fade; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying float a; void main(){ gl_FragColor = vec4(.34, .20, .13, a * a * .34); }' });
const count = o => { let n = 0; o.traverse(m => { if (m.isMesh && m.visible) n += (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3; }); return Math.round(n); };

async function shell(id, o, group) {
  const s = shops.shops[id], lib = await shopLib(id, !!o.lite), hall = await hallLib(s.venue, !!o.lite), tris = {};
  const add = (m, k) => { group.add(m); tris[k] = (tris[k] || 0) + count(m); return m; };
  add(lib[`shop_${id}`].clone(), 'inside');
  add(lib[`shop_${id}_walls`].clone(), 'walls').castShadow = false;        // high walls all round: a real shadow would darken half the room, `_shade` holds the soft one at their foot
  if (!o.noOut) add(lib[`shop_${id}_out`].clone(), 'outside');
  const g = add(lib[`shop_${id}_glass`].clone(), 'glass'); g.material = glassMat; g.castShadow = g.receiveShadow = false; g.renderOrder = 2;
  const sh = lib[`shop_${id}_shade`].clone(); if (!sh.geometry.attributes.fade) { // how far the shadow has faded = the first number of COLOR_0, read back out of the shaded colour
    const c = sh.geometry.attributes.color, k = new THREE.Color(colours(id).palette.kick).r; sh.geometry.setAttribute('fade', new THREE.BufferAttribute(Float32Array.from({ length: c.count }, (_, i) => (c.getX(i) / k - .68) / .32), 1)); }
  sh.material = shadeMat; sh.castShadow = sh.receiveShadow = false; sh.renderOrder = 1; add(sh, 'shade');
  const by = {}; for (const [n, x, z, yaw] of s.floor) (by[n] ??= []).push([x, z, yaw]);
  for (const [n, list] of Object.entries(by)) { const m = new THREE.InstancedMesh(hall[n].geometry, hall[n].material, list.length); m.receiveShadow = true;
    list.forEach(([x, z, yaw], i) => m.setMatrixAt(i, new THREE.Matrix4().makeRotationY(yaw * Math.PI / 180).setPosition(x, 0, z))); m.frustumCulled = false; group.add(m); tris.floor = (tris.floor || 0) + list.length * count(hall[n]); }
  const D = dining.doors[s.venue], door = new THREE.Group(); door.position.set((s.door.cell[0] + .5 - s.cells[0] / 2) * T, 0, (s.door.cell[1] + .5 - s.cells[1] / 2) * T); door.rotation.y = (s.door.yaw || 0) * Math.PI / 180; door.add(hall[D.front].clone());
  for (const l of D.leaves) { const leaf = hall[l.node].clone(); leaf.position.set(...l.hinge); leaf.rotation.y = (o.open || 0) * l.open * Math.PI / 180; door.add(leaf); }
  if (o.open) { const view = hall[D.view].clone(); view.material = new THREE.MeshBasicMaterial({ vertexColors: true }); view.castShadow = false; door.add(view); }
  add(door, 'door');
  return tris;
}
// ---- what the other files bring: machines, tables, food, people
const above = m => { const g = m.geometry, p = g.attributes.position, ix = g.index.array, keep = []; for (let i = 0; i < ix.length; i += 3) { const y = [0, 1, 2].map(k => p.getY(ix[i + k])); if (Math.min(...y) >= .5185 && Math.max(...y) > .525) keep.push(ix[i], ix[i + 1], ix[i + 2]); }
  const h = g.clone(); h.setIndex(keep); const q = new THREE.Mesh(h, m.material); q.castShadow = q.receiveShadow = true; return q; };
const lit = hex => { const c = new THREE.Color(hex); return '#' + new THREE.Color().setRGB(...['r', 'g', 'b'].map(k => Math.min(1, c[k] / .72))).getHexString(); };
async function fill(id, o, group, chefs) {
  const s = shops.shops[id], sc = SCENES[id], [W, H] = s.cells, X = c => (c + .5 - W / 2) * T, Z = c => (c + .5 - H / 2) * T, tris = {};
  const add = (m, k, x, y, z, yaw = 0, scale = 1) => { m.position.set(x, y, z); m.rotation.y = yaw * Math.PI / 180; m.scale.setScalar(scale); group.add(m); tris[k] = (tris[k] || 0) + count(m); };
  const kit = await once('kit' + id, () => loadKitchen(G + 'kitchen/kitchen-kit.glb', kitSlots, { ...kitBase, ...Object.fromEntries(Object.entries(sc.kit || {}).map(([k, v]) => [k, lit(v)])) }));
  const hall = await hallLib(s.venue, !!o.lite), food = await once('food' + !!o.lite, async () => loadFoods(`${G}ingredients/foods${o.lite ? '-lite' : ''}.glb`, await json(G + 'ingredients/foods.json'))), fillers = await once('fillers' + s.venue, () => loadFoods(`${G}shops/fillers.glb`, venueOf(shops, s.venue)));
  if (o.machines !== false) for (const [n, c, r, yaw = 0, whole] of sc.machines) kit[n] || console.error('no model', n, Object.keys(kit).join()), add(whole ? kit[n].clone() : above(kit[n]), 'machines', X(c), 0, Z(r), yaw);
  if (o.tables !== false) for (const [n, c, r, yaw = 0] of sc.tables) add((hall[n] || console.error('no model', n)).clone(), 'tables', X(c), 0, Z(r), yaw);
  if (o.empty) return tris;
  for (const [n, c, r, y = TOP, yaw = 0, scale = 1, dx = 0, dz = 0] of sc.food) add((food[n] || fillers[n] || console.error('no model', n)).clone(), 'food', X(c) + dx, y, Z(r) + dz, yaw, scale);
  for (const p of sc.people) {
    const wear = { hat: p.who, hair: p.who, eyes: p.who, mouth: p.who, outfit: p.who, acc: p.who }, ch = new Chef(parts, wear, q => ({ ...pals.palettes[wear.hair], ...pals.palettes[q.cat === 'base' ? wear.eyes : q.var] }), q => pals.gloss?.[q.var], pals.stride, pals.lift);
    ch.root.position.set(X(p.at[0]), 0, Z(p.at[1])); ch.root.rotation.y = (p.yaw || 0) * Math.PI / 180; if (p.walk !== undefined) ch.pose(1, p.walk); else ch.pose(0, 0);
    if (p.sit) { ch.root.position.y = .105; ch.j.legL.rotation.x = ch.j.legR.rotation.x = -1.32; ch.j.armL.rotation.set(-.75, 0, .10); ch.j.armR.rotation.set(-.75, 0, -.10); }
    const b = new THREE.Mesh(blobGeo, blobMat); b.position.y = .004 - ch.root.position.y; ch.root.add(b); group.add(ch.root); chefs.push(ch); if (sc.size) { ch.root.scale.setScalar(sc.size); if (p.sit) ch.root.position.y += (1 - sc.size) * HIP; b.position.y = (.004 - ch.root.position.y) / sc.size; } tris.people = (tris.people || 0) + ch.triangles;
  }
  return tris;
}
const ICON = {
  cola: '<svg width="20" height="24" viewBox="0 0 20 24"><path d="M12 7l2-6h4" fill="none" stroke="#c9553c" stroke-width="1.8" stroke-linecap="round"/><path d="M3 7h14l-1.6 14.4a1.6 1.6 0 0 1-1.6 1.4H6.200a1.600 1.600 0 0 1-1.600-1.400z" fill="#c9553c"/><path d="M3.700 12.500h12.600l-.5 4.600H4.200z" fill="#fff6e6"/><rect x="2" y="5.400" width="16" height="2.800" rx="1.400" fill="#f4ead6" stroke="#b99d78" stroke-width=".6"/></svg>',
  salad: '<svg width="24" height="24" viewBox="0 0 24 24"><ellipse cx="12" cy="15" rx="11" ry="7" fill="#f7f0e0" stroke="#c7b18c" stroke-width=".8"/><circle cx="6.800" cy="12.500" r="3.800" fill="#d2563f"/><circle cx="11" cy="10.800" r="3.800" fill="#fffaf0" stroke="#dccfae" stroke-width=".6"/><circle cx="15.200" cy="11.200" r="3.800" fill="#d2563f"/><circle cx="18.200" cy="13.800" r="3.200" fill="#fffaf0" stroke="#dccfae" stroke-width=".6"/><path d="M12 16c-3-1-4-4-2-6 3 1 4 4 2 6z" fill="#6f9a58"/></svg>',
  shrimp: '<svg width="24" height="24" viewBox="0 0 24 24"><path d="M18 5C9 2 3 7 4 13c.8 5 6 7.500 11 6l-1-4c-3 .8-5.500-.2-5.800-2.400C7.900 10 11 8.500 16 9.500z" fill="#d08a42"/><path d="M15 19l5 2.500-1.200-4zM14.600 16l5.600-1-3 3z" fill="#d9705a"/></svg>',
  pizza: '<svg width="24" height="24" viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill="#d29a55"/><circle cx="12" cy="12" r="8.6" fill="#f2c867"/><g fill="#c9553c"><circle cx="8" cy="9" r="2"/><circle cx="15.5" cy="8.5" r="2"/><circle cx="12" cy="15.5" r="2"/></g></svg>',
  fries: '<svg width="24" height="24" viewBox="0 0 24 24"><g fill="#eab54c" stroke="#b98432" stroke-width=".8"><rect x="6" y="3" width="3" height="12" transform="rotate(-8 7 9)"/><rect x="10.4" y="2" width="3" height="13"/><rect x="15" y="3" width="3" height="12" transform="rotate(8 16 9)"/></g><path d="M4 11h16l-2 11H6z" fill="#7fa3b5"/></svg>',
  chicken: '<svg width="24" height="24" viewBox="0 0 24 24"><path d="M15 14l5 5" stroke="#f4ead6" stroke-width="3.4" stroke-linecap="round"/><path d="M4 6c3-5 11-3 13 3 1 3 0 6-3 7-6 2-13-4-10-10z" fill="#c78438"/></svg>' };
let room = null;
window.shot = async o => {
  const w = o.w || 852, h = o.h || 393, id = o.shop, s = shops.shops[id], cam = st.camera, chefs = [];
  room?.removeFromParent(); room = new THREE.Group(); st.scene.add(room);
  const tris = await shell(id, o, room); if (!o.bare) Object.assign(tris, await fill(id, o, room, chefs));
  Object.assign(st.sun.shadow.camera, { left: -8, right: 8, top: 6.5, bottom: -6.5, near: .5, far: 24 }); st.sun.shadow.camera.updateProjectionMatrix(); const px = o.shadow || 2048; if (st.sun.shadow.mapSize.x !== px) { st.sun.shadow.mapSize.set(px, px); st.sun.shadow.map?.dispose(); st.sun.shadow.map = null; }
  st.sun.shadow.bias = -.0004; st.sun.shadow.normalBias = .018; st.sun.shadow.radius = 4;
  st.sun.position.set(-3.2, 7.5, 4.6); st.scene.background = new THREE.Color(o.bg || (s.venue === 'bay-buffet' ? '#5b95a4' : '#8f9f76'));
  st.renderer.setSize(w, h); cam.aspect = w / h; cam.near = 1; cam.far = 60; cam.clearViewOffset();
  if (o.at) { const [az, el, d] = [(o.az || 0) * Math.PI / 180, (o.el ?? 50) * Math.PI / 180, o.d || 6]; cam.fov = o.fov || 24; cam.position.set(o.at[0] + d * Math.sin(az) * Math.cos(el), o.at[1] + d * Math.sin(el), o.at[2] + d * Math.cos(az) * Math.cos(el)); cam.lookAt(...o.at); if (o.top) { cam.up.set(0, 0, -1); cam.lookAt(...o.at); cam.up.set(0, 1, 0); } }
  else { const v = gameView(w, h, ...s.cells, o.u, o.safe); cam.fov = FOV; cam.position.set(0, v.d * Math.sin(PITCH), v.d * Math.cos(PITCH)); cam.lookAt(0, 0, 0); cam.setViewOffset(w, h, -v.shift[0], -v.shift[1], w, h); }
  cam.updateProjectionMatrix(); st.renderer.render(st.scene, cam); tris.calls = st.renderer.info.render.calls;
  document.querySelectorAll('.b').forEach(e => e.remove());
  if (o.bubbles) for (const p of SCENES[id].people.filter(p => p.order)) { // where the game would draw an order: over the head, always on top of the picture
    const v = new THREE.Vector3((p.at[0] + .5 - s.cells[0] / 2) * T, 1.18 * (SCENES[id].size || 1), (p.at[1] + .5 - s.cells[1] / 2) * T).project(cam), e = document.createElement('div'); e.className = 'b'; e.style.left = (v.x + 1) / 2 * w + 'px'; e.style.top = (1 - v.y) / 2 * h - 5 + 'px'; e.innerHTML = [p.order].flat().map(k => ICON[k]).join(''); document.body.append(e); }
  return tris;
};
const q = new URLSearchParams(location.search); if (q.get('shop')) { const go = () => window.shot({ shop: q.get('shop'), lite: q.has('lite'), empty: q.has('empty'), bare: q.has('bare'), w: innerWidth, h: innerHeight }); addEventListener('resize', go); go(); }
window.ready = true;
