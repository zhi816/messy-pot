import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import LAYOUT from './layout.js';

// ------------------------------------------------------------------ palette
const SKIN = ['#ffe3cf', '#fbd3b5', '#f1bf97', '#dca07a', '#b97b57', '#8a5a40'];
const HAIR = ['#5a3b2e', '#2f2423', '#8c5a3c', '#d79a5b', '#f4d58d', '#f19a8a', '#9cc7e6', '#b9a3dc'];
const HAT = ['#fffaf1', '#f6e6c8', '#ffd3cc', '#cfe7d2', '#cfe3f2', '#ef5a45', '#f7c95b', '#8bc79b'];
const OUTFIT = ['#fffaf1', '#f7d79a', '#9fd3e6', '#f4a99b', '#b6dba9', '#c9b6e6', '#f08c5a', '#6f8fb8'];
const APRON = ['#ef6a52', '#5fa3c8', '#7dbb6f', '#f2bd4f', '#e98cab', '#8b6fc4', '#6b4f43', '#fffaf1'];
const ACCENT = ['#ef5a45', '#f7c95b', '#5fa3c8', '#7dbb6f', '#e98cab', '#8b6fc4', '#fffaf1', '#5a3b2e'];
const FIXED = {
  ink: '#3d2a24', white: '#ffffff', mouth: '#9b3f3c', tongue: '#f48b84', shoe: '#8a5a44',
  sclera: '#fffdf8', pupil: '#2a1913', lid: '#5e2f25', freckle: '#d9937a', leafDark: '#3f8f45',
  yolk: '#ffbf2e', cone: '#e0a25e', coneDark: '#b97a3f', paint1: '#5fa3c8', paint2: '#f3c15a', paint3: '#ef6a52',
  button: '#f3c15a', leaf: '#68b85a', tomato: '#ef5a45', flesh: '#ff9f86', stem: '#fbeedd', mushroom: '#c78456',
  onion: '#f2c6a0', onionTip: '#c98a5e', onionIn: '#f8ead8', plate: '#fffaf2', plateRim: '#bfe0e8', bowl: '#fff3e3',
};
const SOUP = { tomato: '#f06a4d', mush: '#c99a72', onion: '#f2cf8a' };
const NAMES = {
  hair: { bob: '圓圓鮑伯', buns: '雙丸子', tuft: '呆毛短髮', pony: '側馬尾', curly: '捲捲短髮' },
  hat: { toque: '經典廚師帽', tomato: '番茄帽', mushroom: '蘑菇帽', egg: '荷包蛋', icecream: '融化甜筒', beret: '小畫家帽', sprout: '小嫩芽', bun: '包子帽', none: '不戴' },
  outfit: { coatapron: '主廚＋圍裙', coat: '雙排扣', bib: '襯衫＋圍兜', over: '吊帶褲' },
  eyes: { round: '圓眼', glance: '偷瞄', sparkle: '亮晶晶', sleepy: '睏睏眼', happy: '笑瞇瞇', wink: '眨眼' },
  mouth: { smile: '微笑', smirk: '歪嘴笑', open: '開心', cat: '貓嘴', pout: '嘟嘴' },
  acc: { none: '不戴', scarf: '小領巾', bow: '蝴蝶結', glasses: '圓眼鏡', flower: '小花夾', freckles: '小雀斑' },
};
const ITEM_NAME = { tomato: '番茄', tomatoCut: '切好的番茄', mush: '蘑菇', mushCut: '切好的蘑菇', onion: '洋蔥', onionCut: '切好的洋蔥', plate: '空盤子', soup: '湯' };
const SOUP_NAME = { tomato: '番茄湯', mush: '蘑菇湯', onion: '洋蔥湯' };
const HAT_DEFAULT = { toque: 0, tomato: 5, mushroom: 5, egg: 0, icecream: 2, beret: 6, sprout: 0, bun: 1, none: 0 };
// hats that cover the crown hide the cowlick tuft
const HIDES_TUFT = new Set(['toque', 'tomato', 'mushroom', 'egg', 'icecream', 'beret', 'bun']);
const IRIS = ['#8c5232', '#6b4a3a', '#3f5f8a', '#6d8a3e', '#6a5aa8', '#4a3328'];
const mixHex = (a, b, t) => col(a).lerp(col(b), t);

const DEFAULT = { skin: 1, hair: 'bob', hairC: 0, hat: 'toque', hatC: 0, outfit: 'coatapron', outfitC: 0, apronC: 0,
  eyes: 'round', mouth: 'smile', blush: true, brows: false, acc: 'scarf', accC: 0 };
const pick = a => a[(Math.random() * a.length) | 0];
function randomCfg() {
  const hat = pick(Object.keys(NAMES.hat).filter(h => h !== 'none'));
  return { skin: (Math.random() * SKIN.length) | 0, hair: pick(Object.keys(NAMES.hair)), hairC: (Math.random() * HAIR.length) | 0,
    hat, hatC: Math.random() < .6 ? HAT_DEFAULT[hat] : (Math.random() * HAT.length) | 0, outfit: pick(Object.keys(NAMES.outfit)),
    outfitC: (Math.random() * OUTFIT.length) | 0, apronC: (Math.random() * APRON.length) | 0, eyes: pick(Object.keys(NAMES.eyes)),
    mouth: pick(Object.keys(NAMES.mouth)), blush: Math.random() < .8, brows: Math.random() < .3, acc: pick(Object.keys(NAMES.acc)), accC: (Math.random() * ACCENT.length) | 0 };
}
let saved = null;
try { saved = JSON.parse(localStorage.getItem('messy-pot-chef-v2')); } catch (e) {}
const cfg = Object.assign({}, DEFAULT, saved || {});

// ------------------------------------------------------------------ renderer
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
const DPR = Math.min(window.devicePixelRatio || 1, 1.75);
renderer.setPixelRatio(DPR);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.02;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene();
scene.background = new THREE.Color('#f3e3cf');
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.55;
const hemi = new THREE.HemisphereLight('#fff4e6', '#e2c09a', 0.85);
scene.add(hemi);
const sun = new THREE.DirectionalLight('#fff0dc', 1.75);
sun.position.set(-3.2, 7.5, 4.6);
sun.castShadow = true;
sun.shadow.mapSize.set(1024, 1024);
Object.assign(sun.shadow.camera, { left: -5, right: 5, top: 4.2, bottom: -4.2, near: 1, far: 18 });
sun.shadow.bias = -0.0008; sun.shadow.normalBias = 0.025; sun.shadow.radius = 4;
scene.add(sun);
const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 60);

const charMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.4, metalness: 0 });
const kitMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.68, metalness: 0 });

// soft contact shadow (one shared texture)
const blobTex = (() => {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d'); const gr = g.createRadialGradient(32, 32, 2, 32, 32, 31);
  gr.addColorStop(0, 'rgba(90,55,35,.42)'); gr.addColorStop(.6, 'rgba(90,55,35,.16)'); gr.addColorStop(1, 'rgba(90,55,35,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(c); return t;
})();
const blobGeo = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
const blobMat = new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false });

// ------------------------------------------------------------------ load
const lb = document.getElementById('lb');
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const loadGLB = (url, w) => new Promise((res, rej) => loader.load(url, res, e => { if (e.total) progress[url] = e.loaded / e.total * w; lb.style.width = (Object.values(progress).reduce((a, b) => a + b, 0) * 100) + '%'; }, rej));
const progress = {};
const [chefGL, kitGL] = await Promise.all([loadGLB('../../assets/glb/characters/chef.glb', .45), loadGLB('../../assets/glb/kitchen/kitchen-sample.glb', .55)]);

function floatAttr(a, n) {
  const out = new Float32Array(a.count * n);
  for (let i = 0; i < a.count; i++) { out[i * n] = a.getX(i); if (n > 1) out[i * n + 1] = a.getY(i); if (n > 2) out[i * n + 2] = a.getZ(i); }
  return new THREE.BufferAttribute(out, n);
}
function cleanGeo(mesh, matrix) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', floatAttr(mesh.geometry.attributes.position, 3));
  g.setAttribute('normal', floatAttr(mesh.geometry.attributes.normal, 3));
  if (mesh.geometry.index) g.setIndex(Array.from(mesh.geometry.index.array));
  if (matrix) g.applyMatrix4(matrix);
  return g;
}
// parts: {group, cat, var, slot, geo}
const PARTS = []; const PIV = {};
chefGL.scene.updateMatrixWorld(true);
chefGL.scene.traverse(o => {
  const u = o.userData; if (!u || !u.group) return;
  const mesh = o.isMesh ? o : o.children.find(c => c.isMesh);
  if (!mesh) return;
  PARTS.push({ group: u.group, cat: u.cat, var: u.var, slot: u.slot, geo: cleanGeo(mesh, mesh === o ? null : mesh.matrix) });
  PIV[u.group] = o.position.clone();
});
// kitchen
let kitchenMesh, kitAO, kitSlot;
kitGL.scene.traverse(o => { if (o.isMesh) kitchenMesh = o; });
{
  const g = kitchenMesh.geometry;
  const geo = cleanGeo(kitchenMesh, kitchenMesh.parent && kitchenMesh.parent !== kitGL.scene ? null : null);
  kitchenMesh.updateWorldMatrix(true, false);
  geo.applyMatrix4(kitchenMesh.matrixWorld);
  // COLOR_0 = (baked AO, palette slot / 63, 0): one mesh, recoloured per venue
  const src = g.attributes.color, n = src.count;
  kitAO = new Float32Array(n); kitSlot = new Uint8Array(n);
  for (let i = 0; i < n; i++) { kitAO[i] = src.getX(i); kitSlot[i] = Math.round(src.getY(i) * 63); }
  geo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
  kitchenMesh = new THREE.Mesh(geo, kitMat);
  kitchenMesh.receiveShadow = true; kitchenMesh.castShadow = true;
  scene.add(kitchenMesh);
}

// venues: same meshes, new palette
const VENUE_KEYS = Object.keys(LAYOUT.venues);
let venue = localStorage.getItem('messy-pot-venue') || 'cosy'; if (!LAYOUT.venues[venue]) venue = 'cosy';
function applyVenue(key) {
  venue = key; const v = LAYOUT.venues[key]; localStorage.setItem('messy-pot-venue', key);
  const pal = LAYOUT.slots.map(sl => new THREE.Color(v.pal[sl] || '#ff00ff'));
  const col = kitchenMesh.geometry.attributes.color.array;
  for (let i = 0; i < kitAO.length; i++) { const c = pal[kitSlot[i]], k = 0.42 + 0.58 * kitAO[i]; col[i * 3] = c.r * k; col[i * 3 + 1] = c.g * k; col[i * 3 + 2] = c.b * k; }
  kitchenMesh.geometry.attributes.color.needsUpdate = true;
  scene.background = new THREE.Color(v.bg); sun.color.set(v.light);
  const dark = key === 'night'; hemi.intensity = dark ? 0.6 : 0.85; sun.intensity = dark ? 1.45 : 1.75;
  const el = document.getElementById('venueName'); if (el) el.textContent = v.name;
}
applyVenue(venue);
document.getElementById('venue').addEventListener('click', e => { e.stopPropagation(); applyVenue(VENUE_KEYS[(VENUE_KEYS.indexOf(venue) + 1) % VENUE_KEYS.length]); });

// colours in linear working space
const col = hex => new THREE.Color(hex);
function slotColour(slot, c) {
  switch (slot) {
    case 'skin': return col(SKIN[c.skin]);
    // airbrushed cheeks: five steps from the skin tone toward warm pink
    case 'blush': return mixHex(SKIN[c.skin], '#ff8a84', .16);
    case 'blush2': return mixHex(SKIN[c.skin], '#ff8a84', .30);
    case 'blush3': return mixHex(SKIN[c.skin], '#ff8a84', .44);
    case 'blush4': return mixHex(SKIN[c.skin], '#ff8a84', .58);
    case 'blushCore': return mixHex(SKIN[c.skin], '#ff8a84', .72);
    case 'iris': return col(IRIS[c.hairC % IRIS.length]);
    case 'hair': return col(HAIR[c.hairC]);
    case 'hairdark': return col(HAIR[c.hairC]).multiplyScalar(.6);
    case 'hat': return col(HAT[c.hatC]);
    case 'outfit': return col(OUTFIT[c.outfitC]);
    case 'apron': return col(APRON[c.apronC]);
    case 'apronDark': return col(APRON[c.apronC]).multiplyScalar(.82);
    case 'accent': return col(ACCENT[c.accC]);
    case 'pants': return c.outfit === 'over' ? col(APRON[c.apronC]).multiplyScalar(.9) : col('#6d5249');
    case 'soup': return col(SOUP[c.soup || 'tomato']);
    default: return col(FIXED[slot] || '#ff00ff');
  }
}
function coloured(geo, color) {
  const g = geo.clone(); const n = g.attributes.position.count; const a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { a[i * 3] = color.r; a[i * 3 + 1] = color.g; a[i * 3 + 2] = color.b; }
  g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g;
}
function wants(p, c) {
  switch (p.cat) {
    case 'base': return true;
    case 'hair': return p.var === c.hair && !(p.var === 'tuft' && HIDES_TUFT.has(c.hat));
    case 'hat': return p.var === c.hat;
    case 'outfit': return p.var === c.outfit;
    case 'eyes': return p.var === c.eyes;
    case 'mouth': return p.var === c.mouth;
    case 'blush': return c.blush;
    case 'brows': return c.brows;
    case 'acc': return p.var === c.acc;
    default: return false;
  }
}
function buildGroups(c) {
  const out = {};
  for (const p of PARTS) {
    if (p.group === 'prop' || !wants(p, c)) continue;
    (out[p.group] ||= []).push(coloured(p.geo, slotColour(p.slot, c)));
  }
  for (const k in out) { const m = mergeGeometries(out[k], false); out[k].forEach(g => g.dispose()); out[k] = m; }
  return out;
}
const propCache = {};
function propGeo(name, soup) {
  const key = name + (soup || '');
  if (propCache[key]) return propCache[key];
  const list = PARTS.filter(p => p.group === 'prop' && p.var === name).map(p => coloured(p.geo, slotColour(p.slot, { soup })));
  return (propCache[key] = mergeGeometries(list, false));
}
function makeItem(type, soup) {
  const m = new THREE.Mesh(propGeo(type, soup), charMat);
  m.castShadow = true; m.userData = { type, soup };
  return m;
}

// ------------------------------------------------------------------ grid
const { T, layout: GRID, stations: ST } = LAYOUT;
const ROWS = GRID.length, COLS = GRID[0].length;
const tileX = c => (c - (COLS - 1) / 2) * T, tileZ = r => (r - (ROWS - 1) / 2) * T;
const toTile = (x, z) => [Math.round(x / T + (COLS - 1) / 2), Math.round(z / T + (ROWS - 1) / 2)];
const walk = (c, r) => r >= 0 && r < ROWS && c >= 0 && c < COLS && GRID[r][c] === '.';
const stationAt = {};
for (const s of ST) { s.item = null; s.top = new THREE.Vector3(...s.top); stationAt[s.c + ',' + s.r] = s; s.pot = s.kind === 'S' && s.c === 3; if (s.pot) Object.assign(s, { contents: [], cook: 0, done: null }); }
function astar(sc, sr, gc, gr) {
  const key = (c, r) => r * COLS + c; const open = [[sc, sr]]; const g = { [key(sc, sr)]: 0 }; const from = {};
  const h = (c, r) => Math.hypot(c - gc, r - gr); const f = { [key(sc, sr)]: h(sc, sr) };
  const closed = new Set();
  while (open.length) {
    open.sort((a, b) => f[key(...a)] - f[key(...b)]);
    const [c, r] = open.shift(); const k = key(c, r);
    if (c === gc && r === gr) { const path = [[c, r]]; let kk = k; while (from[kk] !== undefined) { kk = from[kk]; path.unshift([kk % COLS, (kk / COLS) | 0]); } return path; }
    closed.add(k);
    for (let dc = -1; dc <= 1; dc++) for (let dr = -1; dr <= 1; dr++) {
      if (!dc && !dr) continue; const nc = c + dc, nr = r + dr;
      if (!walk(nc, nr)) continue;
      if (dc && dr && (!walk(c + dc, r) || !walk(c, r + dr))) continue;   // no corner cutting
      const nk = key(nc, nr); if (closed.has(nk)) continue;
      const ng = g[k] + (dc && dr ? 1.414 : 1);
      if (g[nk] === undefined || ng < g[nk]) { g[nk] = ng; f[nk] = ng + h(nc, nr); from[nk] = k; if (!open.some(o => o[0] === nc && o[1] === nr)) open.push([nc, nr]); }
    }
  }
  return null;
}
function lineClear(a, b) {     // sample segment for walkable tiles (path smoothing)
  const d = a.distanceTo(b); const n = Math.ceil(d / (T * 0.2));
  for (let i = 0; i <= n; i++) {
    const p = a.clone().lerp(b, i / n);
    for (const [ox, oz] of [[.2, .2], [-.2, .2], [.2, -.2], [-.2, -.2]]) { const [c, r] = toTile(p.x + ox * T, p.z + oz * T); if (!walk(c, r)) return false; }
  }
  return true;
}

// ------------------------------------------------------------------ chef
const chefs = [];
class Chef {
  constructor(c, tile, isPlayer) {
    this.cfg = Object.assign({}, c); this.isPlayer = isPlayer;
    this.root = new THREE.Group(); this.bob = new THREE.Group(); this.root.add(this.bob);
    this.pivots = {};
    for (const g of ['body', 'head', 'armL', 'armR', 'legL', 'legR']) {
      const p = new THREE.Group(); p.position.copy(PIV[g] || new THREE.Vector3()); this.pivots[g] = p;
      (g === 'head' ? this.bob : this.bob).add(p);
    }
    const ep = new THREE.Group(); ep.position.copy(PIV.eyes).sub(PIV.head); this.pivots.head.add(ep); this.pivots.eyes = ep;
    this.hold = new THREE.Group(); this.hold.position.set(0, 0.24, 0.27); this.bob.add(this.hold);
    this.blob = new THREE.Mesh(blobGeo, blobMat); this.blob.scale.set(.62, 1, .55); this.blob.position.y = .006; this.blob.renderOrder = 1; this.root.add(this.blob);
    this.meshes = {};
    this.rebuild();
    this.pos = new THREE.Vector3(tileX(tile[0]), 0, tileZ(tile[1])); this.root.position.copy(this.pos);
    this.yaw = 0; this.targetYaw = 0; this.path = []; this.speed = 1.9; this.phase = Math.random() * 6; this.walkAmt = 0;
    this.held = null; this.busy = 0; this.anim = null; this.after = null; this.blinkT = 2 + Math.random() * 3; this.t = Math.random() * 10;
    this.carry = 0; this.hop = 0;
    scene.add(this.root); chefs.push(this);
  }
  rebuild() {
    const groups = buildGroups(this.cfg);
    for (const g of ['body', 'head', 'eyes', 'armL', 'armR', 'legL', 'legR']) {
      const old = this.meshes[g]; if (old) { old.geometry.dispose(); old.parent.remove(old); }
      if (!groups[g]) continue;
      const m = new THREE.Mesh(groups[g], charMat); m.castShadow = true; m.receiveShadow = false;
      this.pivots[g].add(m); this.meshes[g] = m;
    }
  }
  tile() { return toTile(this.pos.x, this.pos.z); }
  goTo(c, r, then) {
    const [sc, sr] = this.tile(); const path = astar(sc, sr, c, r); if (!path) return false;
    // world points + string-pulling
    const pts = path.map(([pc, pr]) => new THREE.Vector3(tileX(pc), 0, tileZ(pr)));
    pts[0] = this.pos.clone();
    const sm = [pts[0]]; let i = 0;
    while (i < pts.length - 1) { let j = pts.length - 1; while (j > i + 1 && !lineClear(pts[i], pts[j])) j--; sm.push(pts[j]); i = j; }
    this.path = sm.slice(1); this.after = then || null; return true;
  }
  update(dt) {
    this.t += dt;
    if (this.busy > 0) { this.busy -= dt; if (this.busy <= 0) { this.anim = null; if (this.onBusyEnd) { const f = this.onBusyEnd; this.onBusyEnd = null; f(); } if (this.queued) { const q = this.queued; this.queued = null; q(); } } }
    let moving = false;
    if (this.path.length && this.busy <= 0) {
      const tgt = this.path[0]; const d = tgt.clone().sub(this.pos); d.y = 0; const dist = d.length();
      const step = this.speed * dt * (0.55 + 0.45 * Math.min(1, this.walkAmt * 2));
      if (dist <= step) { this.pos.copy(tgt); this.path.shift(); if (!this.path.length && this.after) { const f = this.after; this.after = null; f(); } }
      else { d.normalize(); this.pos.addScaledVector(d, step); this.targetYaw = Math.atan2(d.x, d.z); }
      moving = this.path.length > 0 || dist > step;
    }
    // separation between chefs
    for (const o of chefs) { if (o === this) continue; const d = this.pos.clone().sub(o.pos); d.y = 0; const l = d.length(); if (l < .42 && l > 1e-4) { const p = this.pos.clone().addScaledVector(d.normalize(), (.42 - l) * .5); const [c, r] = toTile(p.x, p.z); if (walk(c, r)) this.pos.copy(p); } }
    this.walkAmt = THREE.MathUtils.damp(this.walkAmt, moving ? 1 : 0, 10, dt);
    let dy = this.targetYaw - this.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); this.yaw += dy * Math.min(1, dt * 12);
    this.root.position.copy(this.pos); this.root.rotation.y = this.yaw;
    // --- procedural animation ---
    const w = this.walkAmt; this.phase += dt * (6 + 5.5 * w);
    const s = Math.sin(this.phase * (w > .05 ? 1 : 0.35)); const s2 = Math.sin(this.phase * 2);
    const P = this.pivots; this.carry = THREE.MathUtils.damp(this.carry, this.held ? 1 : 0, 12, dt);
    const idle = 1 - w;
    this.bob.position.y = w * Math.abs(Math.sin(this.phase)) * .045 + idle * (Math.sin(this.t * 2.2) * .006) + this.hop;
    this.bob.rotation.z = w * Math.sin(this.phase) * .11;        // waddle
    this.bob.rotation.x = w * .06;
    const breathe = 1 + idle * Math.sin(this.t * 2.2) * .012;
    this.bob.scale.set(1 / Math.sqrt(breathe), breathe, 1 / Math.sqrt(breathe));
    P.legL.rotation.x = w * Math.sin(this.phase) * .75; P.legR.rotation.x = -w * Math.sin(this.phase) * .75;
    P.legL.position.y = PIV.legL.y + w * Math.max(0, -Math.sin(this.phase)) * .03; P.legR.position.y = PIV.legR.y + w * Math.max(0, Math.sin(this.phase)) * .03;
    const sw = w * Math.sin(this.phase) * .7 * (1 - this.carry);
    let aL = -sw - this.carry * 1.25, aR = sw - this.carry * 1.25;
    let zL = .12 + idle * Math.sin(this.t * 2.2) * .03 - this.carry * .18, zR = -zL;
    if (this.anim === 'chop') { const k = Math.sin(this.t * 22); aR = -1.1 - k * .45; aL = -0.7; zL = .05; }
    if (this.anim === 'wash') { const k = Math.sin(this.t * 14); aR = -1.0 + k * .2; aL = -1.0 - k * .2; zR = -.1 + k * .15; zL = .1 + k * .15; }
    if (this.anim === 'wave') { aR = -2.6 + Math.sin(this.t * 12) * .25; zR = -.4; }
    P.armL.rotation.set(aL, 0, zL); P.armR.rotation.set(aR, 0, zR);
    P.head.rotation.z = -this.bob.rotation.z * .6 + idle * Math.sin(this.t * 1.3) * .05;
    P.head.rotation.x = (this.anim === 'chop' || this.anim === 'wash') ? .25 : idle * Math.sin(this.t * .9) * .03;
    P.head.rotation.y = idle * Math.sin(this.t * .7) * .12;
    // blink
    this.blinkT -= dt; let ey = 1; if (this.blinkT < .12) { ey = Math.abs(this.blinkT - .06) / .06 * .9 + .1; if (this.blinkT <= 0) this.blinkT = 2 + Math.random() * 3.5; }
    if (this.cfg.eyes === 'round' || this.cfg.eyes === 'sparkle' || this.cfg.eyes === 'glance') P.eyes.scale.y = ey; else P.eyes.scale.y = 1;
    this.hop = Math.max(0, this.hop - dt * .3);
    this.blob.scale.set(.62 - this.bob.position.y, 1, .55 - this.bob.position.y);
  }
  setHeld(item) {
    if (this.held) this.hold.remove(this.held);
    this.held = item; if (item) { item.position.set(0, 0, 0); item.rotation.set(0, 0, 0); this.hold.add(item); }
    if (this.isPlayer) updateHeldUI();
  }
}

// ------------------------------------------------------------------ world state & interaction
const potS = ST.find(s => s.pot);
const soupMesh = new THREE.Mesh(new THREE.CylinderGeometry(.15, .15, .02, 28), new THREE.MeshStandardMaterial({ color: SOUP.tomato, roughness: .3 }));
soupMesh.position.copy(potS.top).add(new THREE.Vector3(0, -0.12, 0)); soupMesh.visible = false; scene.add(soupMesh);
const steam = [];
for (let i = 0; i < 5; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(.05, 10, 8), new THREE.MeshStandardMaterial({ color: '#ffffff', transparent: true, opacity: .7, roughness: 1 })); m.visible = false; scene.add(m); steam.push({ m, t: i / 5 }); }
let score = 0;
const RAW = ['tomato', 'mush', 'onion'];
const isRaw = t => RAW.includes(t), isCut = t => t && t.endsWith('Cut');
function placeOn(s, item) { s.item = item; if (item) { item.position.copy(s.top); item.rotation.set(0, Math.random() * .6 - .3, 0); scene.add(item); } }
function takeFrom(s) { const it = s.item; if (it) scene.remove(it); s.item = null; return it; }
function interact(ch, s) {
  const h = ch.held && ch.held.userData.type;
  switch (s.kind) {
    case 'T': case 'M': case 'O':
      if (!ch.held) { ch.setHeld(makeItem({ T: 'tomato', M: 'mush', O: 'onion' }[s.kind])); ch.hop = .05; return true; }
      break;
    case 'P':
      if (!ch.held) { ch.setHeld(makeItem('plate')); return true; }
      break;
    case 'X':
      if (ch.held) { ch.setHeld(null); return true; }
      break;
    case 'K':
      ch.anim = 'wash'; ch.busy = 1.0; ch.onBusyEnd = () => {}; return true;
    case 'B':
      if (isRaw(h) && !s.item) { placeOn(s, ch.held); ch.held = null; ch.setHeld(null); startChop(ch, s); return true; }
      if (!ch.held && s.item && isRaw(s.item.userData.type)) { startChop(ch, s); return true; }
      break;
    case 'S':
      if (s.pot) {
        if (isCut(h) && s.contents.length < 3 && !s.done) { s.contents.push(h.replace('Cut', '')); ch.setHeld(null); refreshPot(); return true; }
        if (h === 'plate' && s.done) { const kind = s.done; ch.setHeld(makeItem('soup', kind)); s.done = null; s.contents = []; s.cook = 0; refreshPot(); return true; }
        return false;
      }
      break;
    case 'W':
      if (h === 'soup') { serve(ch, ch.held.userData.soup, s); ch.setHeld(null); return true; }
      break;
  }
  // generic counter: put / take
  if (ch.held && !s.item) { const it = ch.held; ch.held = null; ch.setHeld(null); placeOn(s, it); return true; }
  if (!ch.held && s.item) { ch.setHeld(takeFrom(s)); return true; }
  if (ch.held && s.item && s.item.userData.type === 'plate' && isCut(h)) return false;
  return false;
}
function startChop(ch, s) {
  ch.anim = 'chop'; ch.busy = 1.5; s.chopT = 0; s.chopper = ch;
  ch.onBusyEnd = () => { if (s.item) { const t = s.item.userData.type; scene.remove(s.item); placeOn(s, makeItem(t + 'Cut')); } s.chopper = null; };
}
function refreshPot() {
  const n = potS.contents.length; soupMesh.visible = n > 0 || !!potS.done;
  soupMesh.position.y = potS.top.y - 0.15 + n * 0.035;
  const kinds = potS.contents; const main = kinds.slice().sort((a, b) => kinds.filter(k => k === b).length - kinds.filter(k => k === a).length)[0] || 'tomato';
  soupMesh.material.color.set(SOUP[potS.done || main]);
  potS.main = main;
}
// ------------------------------------------------------------------ orders
const ordersEl = document.getElementById('orders');
let orders = []; let nextOrder = 2;
const thumbs = {};
function addOrder() {
  const kind = pick(RAW); const o = { kind, t: 70, max: 70, el: document.createElement('div') };
  o.el.className = 'order toy'; o.el.innerHTML = `<img alt="" src="${thumbs['soup_' + kind] || ''}"><div>${SOUP_NAME[kind]}</div><div class="t"><i></i></div>`;
  ordersEl.appendChild(o.el); orders.push(o);
}
function serve(ch, kind, s) {
  let o = orders.find(o => o.kind === kind) || orders[0]; let pts = 8;
  if (o) { pts = o.kind === kind ? 20 + Math.round(o.t / o.max * 10) : 8; o.el.classList.add('done'); setTimeout(() => o.el.remove(), 500); orders = orders.filter(x => x !== o); }
  score += pts; document.getElementById('score').textContent = score;
  floatText('+' + pts, s.top); ch.anim = 'wave'; ch.busy = .6; ch.onBusyEnd = () => {};
}
function floatText(txt, p) {
  const v = p.clone().project(camera); const el = document.createElement('div'); el.className = 'float'; el.textContent = txt;
  el.style.left = ((v.x + 1) / 2 * innerWidth - 16) + 'px'; el.style.top = ((1 - v.y) / 2 * innerHeight - 20) + 'px'; document.body.appendChild(el); setTimeout(() => el.remove(), 1000);
}
// progress rings (board + pot)
function ringEl() { const d = document.createElement('div'); d.className = 'ring'; d.innerHTML = '<svg viewBox="0 0 46 46"><circle cx="23" cy="23" r="19" fill="#fffdf8"/><circle cx="23" cy="23" r="14" fill="none" stroke="#f3e2cc" stroke-width="7"/><circle class="p" cx="23" cy="23" r="14" fill="none" stroke="#8cc49a" stroke-width="7" stroke-linecap="round" stroke-dasharray="88" stroke-dashoffset="88" transform="rotate(-90 23 23)"/></svg>'; d.style.display = 'none'; document.body.appendChild(d); return d; }
const rings = new Map();
function showRing(key, p, frac, colr) {
  let r = rings.get(key); if (!r) { r = ringEl(); rings.set(key, r); }
  const v = p.clone().add(new THREE.Vector3(0, .45, 0)).project(camera);
  r.style.display = 'block'; r.style.left = ((v.x + 1) / 2 * innerWidth) + 'px'; r.style.top = ((1 - v.y) / 2 * innerHeight) + 'px';
  const c = r.querySelector('.p'); c.style.strokeDashoffset = 88 * (1 - frac); c.style.stroke = colr || '#8cc49a';
}
function hideRing(key) { const r = rings.get(key); if (r) r.style.display = 'none'; }

// ------------------------------------------------------------------ stations: approach tile
function approach(ch, s) {
  const [cc, cr] = ch.tile(); let best = null;
  for (const [dc, dr] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) {
    const c = s.c + dc, r = s.r + dr; if (!walk(c, r)) continue;
    const p = astar(cc, cr, c, r); if (!p) continue;
    if (!best || p.length < best.len) best = { c, r, len: p.length };
  }
  return best;
}
function sendTo(ch, s, onDone) {
  const a = approach(ch, s); if (!a) return false;
  ch.goTo(a.c, a.r, () => {
    ch.targetYaw = Math.atan2(tileX(s.c) - ch.pos.x, tileZ(s.r) - ch.pos.z);
    setTimeout(() => { const ok = interact(ch, s); onDone && onDone(ok); }, 120);
  });
  return true;
}

// ------------------------------------------------------------------ chefs
const player = new Chef(cfg, [4, 4], true);
const npcs = [new Chef(randomCfg(), [1, 2], false), new Chef(randomCfg(), [6, 1], false)];
// NPC brain: help make soup
function npcThink(n) {
  if (n.path.length || n.busy > 0 || n.waiting > 0) return;
  const h = n.held && n.held.userData.type; const boards = ST.filter(s => s.kind === 'B');
  let target = null;
  if (!h) {
    const cutOnBoard = boards.find(b => b.item && isCut(b.item.userData.type) && !b.chopper && potS.contents.length < 3 && !potS.done);
    if (potS.done && n === npcs[1] && !chefs.some(c => c !== n && c.held && c.held.userData.type === 'plate')) target = ST.find(s => s.kind === 'P');
    else if (cutOnBoard) target = cutOnBoard;
    else if (potS.contents.length + boards.filter(b => b.item).length < 3 && boards.some(b => !b.item && !b.reserved)) target = ST.find(s => s.kind === pick(['T', 'M', 'O']));
    else target = pick(ST.filter(s => s.kind === 'K' || s.kind === 'C'));
    if (target && target.kind === 'C') { const [c, r] = [1 + ((Math.random() * (COLS - 2)) | 0), 1 + ((Math.random() * (ROWS - 1)) | 0)]; if (walk(c, r)) n.goTo(c, r, () => { n.waiting = 1 + Math.random() * 2; }); return; }
  } else if (isRaw(h)) { target = boards.find(b => !b.item && !b.reserved); if (target) target.reserved = n; }
  else if (isCut(h)) target = potS.contents.length < 3 && !potS.done ? potS : null;
  else if (h === 'plate') target = potS.done ? potS : null;
  else if (h === 'soup') target = ST.find(s => s.kind === 'W');
  if (!target) { n.waiting = 1; return; }
  if (!sendTo(n, target, () => { if (target.reserved === n) target.reserved = null; n.waiting = .4 + Math.random() * .6; })) n.waiting = 1;
}

// ------------------------------------------------------------------ input
const ray = new THREE.Raycaster(); const ndc = new THREE.Vector2();
let mode = 'custom';
canvas.addEventListener('pointerdown', e => {
  if (mode !== 'play') return;
  ndc.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1); ray.setFromCamera(ndc, camera);
  const hit = ray.intersectObject(kitchenMesh, false)[0]; let p = hit ? hit.point : null;
  if (!p) { const pl = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0); p = new THREE.Vector3(); if (!ray.ray.intersectPlane(pl, p)) return; }
  const fx = document.createElement('div'); fx.className = 'tapfx'; fx.style.left = e.clientX + 'px'; fx.style.top = e.clientY + 'px'; document.body.appendChild(fx); setTimeout(() => fx.remove(), 450);
  const [c, r] = toTile(p.x, p.z); const s = stationAt[c + ',' + r];
  hideHint();
  if (s) { command(() => sendTo(player, s)); marker(tileX(c), tileZ(r), s.top.y + .02, true); return; }
  if (walk(c, r)) { command(() => player.goTo(c, r)); marker(tileX(c), tileZ(r), .01, false); }
});
// a tap during a short action (chop, wave) is kept and runs right after it
function command(f) { if (player.busy > 0) player.queued = f; else { player.queued = null; f(); } }
// tap marker in world
const markGeo = new THREE.RingGeometry(.16, .24, 32).rotateX(-Math.PI / 2);
const markMesh = new THREE.Mesh(markGeo, new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: .9, depthWrite: false }));
markMesh.visible = false; markMesh.renderOrder = 2; scene.add(markMesh); let markT = 0;
function marker(x, z, y, st) { markMesh.position.set(x, y, z); markMesh.material.color.set(st ? '#f7c95b' : '#ffffff'); markT = .6; markMesh.visible = true; }
const hintEl = document.getElementById('hint'); let hintHidden = false;
function hideHint() { if (!hintHidden) { hintHidden = true; setTimeout(() => hintEl.classList.add('hide'), 1600); } }

// ------------------------------------------------------------------ camera framing
const KB = new THREE.Box3().setFromObject(kitchenMesh);
let camGoal = { pos: new THREE.Vector3(), tgt: new THREE.Vector3() }; const camNow = { pos: new THREE.Vector3(), tgt: new THREE.Vector3() };
function frame() {
  const w = innerWidth, h = innerHeight; const aspect = w / h; camera.aspect = aspect; camera.updateProjectionMatrix();
  if (mode === 'play') {
    // fit the diorama between the HUD rows; binary search on distance
    const dir = new THREE.Vector3(0, Math.sin(THREE.MathUtils.degToRad(47)), Math.cos(THREE.MathUtils.degToRad(47)));
    const tgt = new THREE.Vector3(0, 0.2, 0.05);
    // fit the walkable tiles and station tops only (the plinth, rim and wall may run under the HUD / off screen)
    const hx = COLS * T / 2, hz = ROWS * T / 2; const pts = []; for (const x of [-hx, hx]) for (const y of [0, 0.62]) for (const z of [-hz, hz]) pts.push(new THREE.Vector3(x, y, z));
    const topPad = 1 - (54 / h) * 2, botPad = -1 + (4 / h) * 2, side = 1 - (8 / w) * 2;
    let lo = 3, hi = 40;
    for (let i = 0; i < 24; i++) {
      const d = (lo + hi) / 2; camera.position.copy(tgt).addScaledVector(dir, d); camera.lookAt(tgt); camera.updateMatrixWorld();
      const ok = pts.every(p => { const v = p.clone().project(camera); return v.x > -side && v.x < side && v.y < topPad && v.y > botPad; });
      ok ? hi = d : lo = d;
    }
    camGoal.pos.copy(tgt).addScaledVector(dir, hi); camGoal.tgt.copy(tgt);
  } else {
    const panelW = Math.min(452, w * .54) + 24; const freeFrac = (w - panelW) / w;       // character sits in the free area on the left
    const tgt = player.pos.clone().add(new THREE.Vector3(0, 0.5, 0));
    const dist = 3.0 / Math.min(1, aspect / 1.6) * (h < 420 ? 1 : 0.92);
    const dir = new THREE.Vector3(0.1, 0.32, 1).normalize();
    camGoal.pos.copy(tgt).addScaledVector(dir, dist);
    // shift so the character is centred in the free area
    const right = new THREE.Vector3().crossVectors(dir, new THREE.Vector3(0, 1, 0)).normalize().negate();
    const halfW = Math.tan(THREE.MathUtils.degToRad(15)) * dist * aspect;
    const shift = halfW * (1 - freeFrac);
    camGoal.tgt.copy(tgt).addScaledVector(right, shift); camGoal.pos.addScaledVector(right, shift);
  }
}
addEventListener('resize', () => { renderer.setSize(innerWidth, innerHeight, false); frame(); });
renderer.setSize(innerWidth, innerHeight, false);

// ------------------------------------------------------------------ thumbnails (rendered with the same models)
const thumbScene = new THREE.Scene(); thumbScene.environment = scene.environment; thumbScene.environmentIntensity = .7;
thumbScene.add(new THREE.HemisphereLight('#fff4e6', '#e2c09a', 1.1)); const tsun = new THREE.DirectionalLight('#fff0dc', 1.6); tsun.position.set(-2, 3, 4); thumbScene.add(tsun);
const thumbCam = new THREE.PerspectiveCamera(24, 1, .05, 20);
const TS = 128; const rt = new THREE.WebGLRenderTarget(TS, TS, { samples: 4, colorSpace: THREE.SRGBColorSpace });
const tcv = document.createElement('canvas'); tcv.width = tcv.height = TS; const tctx = tcv.getContext('2d'); const buf = new Uint8Array(TS * TS * 4);
let thumbChef = null;
function snap(objFn, view) {
  const holder = new THREE.Group(); objFn(holder); thumbScene.add(holder);
  const v = view; thumbCam.position.set(...v.pos); thumbCam.lookAt(...v.tgt); thumbCam.updateProjectionMatrix();
  renderer.setRenderTarget(rt); renderer.setClearColor('#fbeedd', 1); renderer.clear(); renderer.render(thumbScene, thumbCam); renderer.readRenderTargetPixels(rt, 0, 0, TS, TS, buf); renderer.setRenderTarget(null);
  const img = tctx.createImageData(TS, TS); for (let y = 0; y < TS; y++) img.data.set(buf.subarray((TS - 1 - y) * TS * 4, (TS - y) * TS * 4), y * TS * 4);
  tctx.putImageData(img, 0, 0); thumbScene.remove(holder); return tcv.toDataURL('image/png');
}
const VIEW = {
  head: { pos: [0.62, 1.0, 2.15], tgt: [0, 0.76, 0] },
  face: { pos: [-0.1, 0.6, 1.12], tgt: [-0.04, 0.55, 0] },
  body: { pos: [0.7, 0.75, 2.1], tgt: [0, 0.38, 0] },
  item: { pos: [0, 0.42, 0.5], tgt: [0, 0.03, 0] },
};
function chefThumb(over, view) {
  const c = Object.assign({}, cfg, over); const groups = buildGroups(c);
  return snap(h => {
    for (const g of ['body', 'head', 'eyes', 'armL', 'armR', 'legL', 'legR']) {
      if (!groups[g]) continue; const m = new THREE.Mesh(groups[g], charMat);
      const pv = g === 'eyes' ? PIV.eyes : PIV[g]; m.position.copy(pv); if (g === 'armL') m.rotation.z = .12; if (g === 'armR') m.rotation.z = -.12; h.add(m);
    }
    h.rotation.y = -0.18;
  }, VIEW[view]);
}
for (const k of RAW) thumbs['soup_' + k] = snap(h => { const m = new THREE.Mesh(propGeo('soup', k), charMat); m.scale.setScalar(1.2); h.add(m); }, { pos: [0, 0.5, 0.48], tgt: [0, 0.07, 0] });
for (const k of ['tomato', 'tomatoCut', 'mush', 'mushCut', 'onion', 'onionCut', 'plate']) thumbs['item_' + k] = snap(h => h.add(new THREE.Mesh(propGeo(k), charMat)), VIEW.item);

// ------------------------------------------------------------------ customiser UI
const TABS = [
  { id: 'hat', label: '帽子', icon: '<path d="M6 13a4 4 0 0 1-1-7.8A5 5 0 0 1 12 3a5 5 0 0 1 7 2.2A4 4 0 0 1 18 13"/><path d="M6 13h12v5H6z"/>' },
  { id: 'hair', label: '髮型', icon: '<path d="M4 15c0-6 3.6-10 8-10s8 4 8 10"/><path d="M8 10c1.5 1 5 1.5 8-1"/><circle cx="12" cy="15" r="5"/>' },
  { id: 'face', label: '臉', icon: '<circle cx="12" cy="12" r="8.5"/><circle cx="9" cy="11" r="1.2" fill="currentColor"/><circle cx="15" cy="11" r="1.2" fill="currentColor"/><path d="M9.5 15c1.4 1.2 3.6 1.2 5 0"/>' },
  { id: 'outfit', label: '衣服', icon: '<path d="M8 4l4 2 4-2 4 3-2 4h-2v9H8v-9H6L4 7z"/>' },
  { id: 'acc', label: '配件', icon: '<path d="M4 9l8 3-8 3zM20 9l-8 3 8 3z"/><circle cx="12" cy="12" r="1.8" fill="currentColor"/>' },
];
let tab = 'hat';
const tabsEl = document.getElementById('tabs'), pane = document.getElementById('pane');
tabsEl.innerHTML = TABS.map(t => `<button class="tab" role="tab" data-t="${t.id}" aria-selected="${t.id === tab}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${t.icon}</svg>${t.label}</button>`).join('');
tabsEl.onclick = e => { const b = e.target.closest('.tab'); if (!b) return; tab = b.dataset.t; [...tabsEl.children].forEach(x => x.setAttribute('aria-selected', x === b)); renderPane(); };
function optGrid(key, view, extra = {}) {
  return `<div class="grid">` + Object.entries(NAMES[key]).map(([v, n]) => {
    const isNone = v === 'none';
    const img = isNone ? '<div class="none">∅</div>' : `<img alt="" src="${chefThumb(Object.assign({ [key]: v }, key === 'hat' && cfg.hat !== v ? { hatC: HAT_DEFAULT[v] } : {}, extra), view)}">`;
    return `<button class="opt" data-k="${key}" data-v="${v}" aria-pressed="${cfg[key] === v}">${img}<span>${n}</span></button>`;
  }).join('') + `</div>`;
}
function swatches(key, list, label) {
  return `<div class="sec">${label}</div><div class="sw">` + list.map((c, i) => `<button class="dot" style="background:${c}" data-k="${key}" data-i="${i}" aria-pressed="${cfg[key] === i}" aria-label="${label} ${i + 1}"></button>`).join('') + `</div>`;
}
function chips(items) { return `<div class="toggle">` + items.map(([k, l]) => `<button class="chip" data-tog="${k}" aria-pressed="${!!cfg[k]}">${l}</button>`).join('') + `</div>`; }
function renderPane() {
  let h = '';
  if (tab === 'hat') h = `<div class="sec">帽子</div>` + optGrid('hat', 'head') + (cfg.hat !== 'none' ? swatches('hatC', HAT, '帽子顏色') : '');
  if (tab === 'hair') h = `<div class="sec">髮型（拿掉帽子看得最清楚）</div>` + optGrid('hair', 'head', { hat: 'none' }) + swatches('hairC', HAIR, '髮色');
  if (tab === 'face') h = `<div class="sec">眼睛</div>` + optGrid('eyes', 'face') + `<div class="sec">嘴巴</div>` + optGrid('mouth', 'face') + `<div class="sec">細節</div>` + chips([['blush', '腮紅'], ['brows', '眉毛']]) + swatches('skin', SKIN, '膚色');
  if (tab === 'outfit') h = `<div class="sec">衣服</div>` + optGrid('outfit', 'body') + swatches('outfitC', OUTFIT, '衣服顏色') + (cfg.outfit !== 'coat' ? swatches('apronC', APRON, cfg.outfit === 'over' ? '吊帶褲顏色' : '圍裙顏色') : '');
  if (tab === 'acc') h = `<div class="sec">配件</div>` + optGrid('acc', cfg.acc === 'glasses' || cfg.acc === 'flower' ? 'head' : 'body') + (cfg.acc !== 'none' ? swatches('accC', ACCENT, '配件顏色') : '');
  pane.innerHTML = h;
}
pane.onclick = e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.tog) cfg[b.dataset.tog] = !cfg[b.dataset.tog];
  else if (b.dataset.i !== undefined) cfg[b.dataset.k] = +b.dataset.i;
  else if (b.dataset.v) { if (b.dataset.k === 'hat' && cfg.hat !== b.dataset.v) cfg.hatC = HAT_DEFAULT[b.dataset.v]; cfg[b.dataset.k] = b.dataset.v; }
  applyCfg(); const st = pane.scrollTop; renderPane(); pane.scrollTop = st;
};
function applyCfg() { player.cfg = Object.assign({}, cfg); player.rebuild(); player.hop = .06; try { localStorage.setItem('messy-pot-chef-v2', JSON.stringify(cfg)); } catch (e) {} }
document.getElementById('rand').onclick = () => { Object.assign(cfg, randomCfg()); applyCfg(); renderPane(); };
document.getElementById('start').onclick = () => { setMode('play'); };
document.getElementById('dress').onclick = () => { setMode('custom'); };
function setMode(m) {
  mode = m; document.body.classList.toggle('play', m === 'play');
  if (m === 'custom') { player.path = []; player.goTo(4, 4); player.targetYaw = 0; }
  else { player.anim = 'wave'; player.busy = .5; player.onBusyEnd = () => {}; if (!orders.length) { addOrder(); addOrder(); } }
  frame();
}
function updateHeldUI() {
  const el = document.getElementById('held'); const t = player.held && player.held.userData.type;
  el.classList.toggle('empty', !t); if (!t) return;
  document.getElementById('heldimg').src = t === 'soup' ? thumbs['soup_' + player.held.userData.soup] : thumbs['item_' + t];
  document.getElementById('heldtxt').textContent = t === 'soup' ? SOUP_NAME[player.held.userData.soup] : ITEM_NAME[t];
}
renderPane();

// ------------------------------------------------------------------ loop
frame(); camNow.pos.copy(camGoal.pos); camNow.tgt.copy(camGoal.tgt);
let last = performance.now(); let clockT = 180;
const clockEl = document.getElementById('clock');
function tick(now) {
  const dt = Math.min(.05, (now - last) / 1000); last = now;
  simulate(dt, now);
  const t0 = performance.now(); renderer.render(scene, camera); window.__rms = performance.now() - t0;
  window.__frames = (window.__frames || 0) + 1; window.__stats = { calls: renderer.info.render.calls, tris: renderer.info.render.triangles, geos: renderer.info.memory.geometries, tex: renderer.info.memory.textures };
  requestAnimationFrame(tick);
}
// tests can advance the world without waiting for frames
window.__sim = sec => { for (let t = 0; t < sec; t += 1 / 30) simulate(1 / 30, performance.now()); };
let simNow = 0;
function simulate(dt, now) {
  simNow += dt * 1000; now = simNow;
  for (const n of npcs) { n.waiting = (n.waiting || 0) - dt; npcThink(n); }
  for (const c of chefs) c.update(dt);
  if (mode === 'custom') { player.targetYaw = Math.sin(now / 2400) * 0.35; frame(); }
  // camera ease
  camNow.pos.lerp(camGoal.pos, 1 - Math.exp(-dt * 5)); camNow.tgt.lerp(camGoal.tgt, 1 - Math.exp(-dt * 5));
  camera.position.copy(camNow.pos); camera.lookAt(camNow.tgt);
  // stations
  for (const s of ST) if (s.kind === 'B') { if (s.chopper) { s.chopT += dt; showRing('b' + s.c, s.top, Math.min(1, s.chopT / 1.5)); } else hideRing('b' + s.c); }
  if (potS.contents.length === 3 && !potS.done) { potS.cook += dt; showRing('pot', potS.top, Math.min(1, potS.cook / 5), '#f7c95b'); if (potS.cook >= 5) { potS.done = potS.main; refreshPot(); } }
  else if (potS.done) showRing('pot', potS.top, 1, '#f0644a'); else if (potS.contents.length) showRing('pot', potS.top, potS.contents.length / 3 * .34, '#8cc49a'); else hideRing('pot');
  for (const st of steam) { st.m.visible = !!potS.done || potS.cook > 0; st.t = (st.t + dt * .5) % 1; st.m.position.set(potS.top.x + Math.sin(st.t * 9 + st.m.id) * .06, potS.top.y + st.t * .6, potS.top.z); st.m.scale.setScalar(.6 + st.t * 1.4); st.m.material.opacity = (1 - st.t) * .65; }
  if (markT > 0) { markT -= dt; markMesh.scale.setScalar(1 + (0.6 - markT) * .8); markMesh.material.opacity = Math.max(0, markT / .6); if (markT <= 0) markMesh.visible = false; }
  if (mode === 'play') {
    clockT = Math.max(0, clockT - dt); if (clockT === 0) clockT = 180;
    clockEl.textContent = `${(clockT / 60) | 0}:${String((clockT | 0) % 60).padStart(2, '0')}`;
    nextOrder -= dt; if (nextOrder <= 0 && orders.length < 3) { addOrder(); nextOrder = 14; }
    for (const o of [...orders]) { o.t -= dt; const f = Math.max(0, o.t / o.max); o.el.querySelector('i').style.width = (f * 100) + '%'; o.el.classList.toggle('late', f < .3); if (o.t <= 0) { o.el.classList.add('done'); setTimeout(() => o.el.remove(), 500); orders = orders.filter(x => x !== o); } }
  }
}
requestAnimationFrame(tick);
const ld = document.getElementById('loading'); ld.style.opacity = 0; setTimeout(() => ld.remove(), 400);
window.__game = { applyVenue, THREE, camera, kitchenMesh, toTile, astar, walk, setMode, player, cfg, applyCfg, renderPane, chefs, ST, interact, sendTo };
