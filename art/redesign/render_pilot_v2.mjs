// Headless WebGL Three.js renderer for Pilot v2 ("老店新開"):
//   - 1-5 (FLIPPED map: 2F upper rows 0..7, 1F lower rows 7..14): empty & pop at 844x390 and 667x325
//   - 2-3 (bright open pergola arcade): empty & pop at 844x390 and 667x325
//   - Side-by-side vs live shipped 2-1-lite.glb AND 4-2-lite.glb!
//   - Zoomed closeups of 1-5 UP/DOWN split stairs + VV arrows, and 2-3 arcade/hero signs!
//
// Run: node art/redesign/render_pilot_v2.mjs [roundLabel]

import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '../..');
const NODE_MODS = fs.existsSync(path.join(ROOT, 'node_modules/three'))
  ? path.join(ROOT, 'node_modules')
  : '/Users/xuyu/Documents/messy-pot/node_modules';
const require = createRequire(import.meta.url);
const { chromium } = require(path.join(NODE_MODS, '@playwright/test'));

const ROUND = process.argv[2] || 'v2_r1';
const OUT_RAW = path.join('/tmp/pilot-v2-renders', ROUND);
fs.mkdirSync(OUT_RAW, { recursive: true });

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.glb': 'model/gltf-binary',
  '.wasm': 'application/wasm',
};

const HTML = `<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>html,body,canvas{margin:0;padding:0;overflow:hidden;background:#dceef8;}</style>
<script type="importmap">
{"imports":{
  "three":"/nm/three/build/three.module.js",
  "three/addons/":"/nm/three/examples/jsm/"
}}
</script>
</head>
<body>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const DARK = [0.72, 0.56, 0.50];
const TILE = 0.75;
const TOP = 0.52;
const TABLE_TOP = 0.40;
const FOV = 30;
const PITCH = (50 * Math.PI) / 180;

function hexToLin(hex) {
  const v = parseInt((hex || '#ff00ff').slice(1), 16);
  const f = (s) => {
    const x = ((v >> s) & 255) / 255;
    return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
  };
  return [f(16), f(8), f(0)];
}

function makeGlazedMat() {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.62, metalness: 0, side: THREE.DoubleSide });
  m.shadowSide = THREE.DoubleSide;
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\\nattribute float gloss;\\nvarying float vGloss;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\\nvGloss = gloss;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\\n\\nvarying float vGloss;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\\nroughnessFactor = mix(roughnessFactor, 0.16, vGloss);');
  };
  return m;
}

const glassMat = new THREE.MeshStandardMaterial({
  vertexColors: true, roughness: 0.14, transparent: true, opacity: 0.34, depthWrite: false, side: THREE.DoubleSide,
});
const shadeMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, side: THREE.DoubleSide,
  vertexShader: 'attribute vec3 color; varying float a; void main() { a = 1. - color.r; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: 'varying float a; void main() { gl_FragColor = vec4(.34, .22, .16, a * a * .30); }',
});

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 0.94;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
document.body.appendChild(renderer.domElement);

const pmrem = new THREE.PMREMGenerator(renderer);
const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
const glazeMat = makeGlazedMat();

const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);

function makeTable(book, venueId, shopId) {
  const pal = {
    ...(book.palette || {}),
    ...(venueId && book.venues?.[venueId] ? book.venues[venueId] : {}),
    ...(shopId && book.shops?.[shopId]?.palette ? book.shops[shopId].palette : {}),
  };
  return (book.slots || []).map((slot) => {
    const second = book.blend?.[slot];
    const ga = book.gloss?.[slot] ?? 0;
    return {
      a: hexToLin(pal[slot] ?? '#ff00ff'),
      b: hexToLin(pal[second ?? slot] ?? '#ff00ff'),
      ga,
      gb: second ? (book.gloss?.[second] ?? ga) : ga,
    };
  });
}

function decodeGeometry(srcGeo, table, isShade = false, isGlass = false) {
  const g = srcGeo.clone();
  const pos = g.attributes.position;
  const tag = g.attributes.color;
  const n = pos.count;
  const col = new Float32Array(n * 3);
  const gl = new Float32Array(n);
  if (isShade) {
    for (let v = 0; v < n; v++) {
      const r = tag ? tag.getX(v) : 1;
      col[v * 3] = r; col[v * 3 + 1] = r; col[v * 3 + 2] = r;
    }
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    return g;
  }
  for (let v = 0; v < n; v++) {
    const ao = tag ? tag.getX(v) : 1;
    const sIdx = Math.round((tag ? tag.getY(v) : 0) * 63);
    const mix = tag ? tag.getZ(v) : 0;
    const e = table[sIdx] || table[0];
    for (let k = 0; k < 3; k++) {
      col[v * 3 + k] = isGlass
        ? e.a[k] + (e.b[k] - e.a[k]) * mix
        : (e.a[k] + (e.b[k] - e.a[k]) * mix) * (DARK[k] + (1 - DARK[k]) * ao);
    }
    gl[v] = e.ga + (e.gb - e.ga) * mix;
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.setAttribute('gloss', new THREE.BufferAttribute(gl, 1));
  return g;
}

async function loadSharedBundle(urlBase) {
  const [gltf, book] = await Promise.all([
    loader.loadAsync('/glb/' + urlBase + '.glb'),
    fetch('/glb/' + urlBase + '.json').then((r) => r.json()),
  ]);
  const table = makeTable(book);
  const parts = {};
  gltf.scene.traverse((node) => {
    if (node instanceof THREE.Mesh || !node.userData || Object.keys(node.userData).length === 0) return;
    const mesh = node.children.find((c) => c instanceof THREE.Mesh);
    if (!(mesh instanceof THREE.Mesh)) return;
    parts[node.userData.name || node.name] = decodeGeometry(mesh.geometry, table);
  });
  return { parts, book };
}

async function loadShopGLB(urlBase, shopId) {
  const [gltf, book] = await Promise.all([
    loader.loadAsync('/glb/' + urlBase + '.glb'),
    fetch('/glb/' + urlBase.replace(/-lite$/, '') + '.json').then((r) => r.json()),
  ]);
  const shop = book.shops[shopId];
  const table = makeTable(book, shop.venue, shopId);
  const nodes = {};
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse((obj) => {
    if (!(obj instanceof THREE.Mesh)) return;
    let name = '';
    let cur = obj;
    while (cur) {
      const cand = cur.userData?.item || cur.userData?.name || cur.name || '';
      if (cand.startsWith('shop_')) { name = cand; break; }
      cur = cur.parent;
    }
    if (!name) return;
    const isShade = name.endsWith('_shade');
    const isGlass = name.endsWith('_glass');
    const geo = decodeGeometry(obj.geometry, table, isShade, isGlass);
    const mat = isShade ? shadeMat : isGlass ? glassMat : glazeMat;
    const m = new THREE.Mesh(geo, mat);
    m.name = name;
    obj.matrixWorld.decompose(m.position, m.quaternion, m.scale);
    m.castShadow = !isShade && !isGlass;
    m.receiveShadow = !isShade && !isGlass;
    nodes[name] = m;
  });
  console.log('Loaded shop', urlBase, Object.keys(nodes));
  return { nodes, book, shop };
}

function sliceTop(srcGeo, minY) {
  const pos = srcGeo.attributes.position, nrm = srcGeo.attributes.normal, col = srcGeo.attributes.color, gl = srcGeo.attributes.gloss, idx = srcGeo.index;
  const outIdx = [];
  const count = idx ? idx.count : pos.count;
  for (let t = 0; t < count; t += 3) {
    const a = idx ? idx.getX(t) : t, b = idx ? idx.getX(t + 1) : t + 1, c = idx ? idx.getX(t + 2) : t + 2;
    if ((pos.getY(a) + pos.getY(b) + pos.getY(c)) / 3 >= minY) outIdx.push(a, b, c);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', pos.clone());
  if (nrm) g.setAttribute('normal', nrm.clone());
  if (col) g.setAttribute('color', col.clone());
  if (gl) g.setAttribute('gloss', gl.clone());
  g.setIndex(outIdx);
  return g;
}

function makeMiniChef(accent = '#ef7755') {
  const grp = new THREE.Group();
  const mk = (geo, hex, rough = 0.55) => { const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: hex, roughness: rough })); m.castShadow = true; m.receiveShadow = true; return m; };
  const body = mk(new THREE.CapsuleGeometry(0.145, 0.14, 8, 16), '#faf6ee'); body.position.y = 0.23; grp.add(body);
  const apron = mk(new THREE.BoxGeometry(0.22, 0.20, 0.16), accent); apron.position.set(0, 0.20, 0.08); grp.add(apron);
  const head = mk(new THREE.SphereGeometry(0.17, 20, 14), '#f8dfca', 0.42); head.position.y = 0.50; grp.add(head);
  for (const sx of [-1, 1]) {
    const eye = mk(new THREE.SphereGeometry(0.022, 10, 8), '#2b201c', 0.25); eye.position.set(sx * 0.06, 0.49, 0.155); grp.add(eye);
    const cheek = mk(new THREE.SphereGeometry(0.028, 10, 8), '#ef9d8c', 0.65); cheek.scale.set(1.2, 0.7, 0.4); cheek.position.set(sx * 0.105, 0.46, 0.14); grp.add(cheek);
  }
  const hatBand = mk(new THREE.CylinderGeometry(0.155, 0.15, 0.08, 18), '#ffffff'); hatBand.position.y = 0.63; grp.add(hatBand);
  const hatTop = mk(new THREE.SphereGeometry(0.175, 18, 12), '#ffffff'); hatTop.scale.set(1.0, 0.75, 1.0); hatTop.position.y = 0.71; grp.add(hatTop);
  return grp;
}

function makeMiniGuest(coat = '#6893a6', hair = '#523b30') {
  const grp = new THREE.Group();
  const mk = (geo, hex, rough = 0.55) => { const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: hex, roughness: rough })); m.castShadow = true; m.receiveShadow = true; return m; };
  const body = mk(new THREE.CapsuleGeometry(0.125, 0.12, 8, 14), coat); body.position.y = 0.21; grp.add(body);
  const head = mk(new THREE.SphereGeometry(0.145, 18, 12), '#f6dcc4', 0.44); head.position.y = 0.45; grp.add(head);
  const cap = mk(new THREE.SphereGeometry(0.152, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.58), hair); cap.position.y = 0.47; grp.add(cap);
  for (const sx of [-1, 1]) {
    const eye = mk(new THREE.SphereGeometry(0.018, 8, 8), '#2c201b', 0.25); eye.position.set(sx * 0.05, 0.44, 0.132); grp.add(eye);
  }
  return grp;
}

function makePot(hex = '#58a98a') {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.32) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const burner = m(new THREE.CylinderGeometry(0.24, 0.26, 0.06, 20), '#4a4e50', 0.5); burner.position.y = 0.03; g.add(burner);
  const pot = m(new THREE.CylinderGeometry(0.21, 0.19, 0.22, 24), hex, 0.26); pot.position.y = 0.17; g.add(pot);
  const broth = m(new THREE.CylinderGeometry(0.18, 0.18, 0.03, 20), '#f2c453', 0.20); broth.position.y = 0.27; g.add(broth);
  const rim = m(new THREE.TorusGeometry(0.21, 0.016, 8, 24), '#e2e6e6', 0.24); rim.rotation.x = Math.PI / 2; rim.position.y = 0.28; g.add(rim);
  return g;
}

function makeGriddle() {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.32) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const base = m(new THREE.BoxGeometry(0.66, 0.10, 0.56), '#dce2e6', 0.30); base.position.y = 0.05; g.add(base);
  const plate = m(new THREE.BoxGeometry(0.58, 0.04, 0.46), '#373e44', 0.26); plate.position.set(0, 0.11, -0.02); g.add(plate);
  const guard = m(new THREE.BoxGeometry(0.62, 0.08, 0.03), '#c6cdd2', 0.3); guard.position.set(0, 0.14, -0.25); g.add(guard);
  for (const kx of [-0.18, 0, 0.18]) {
    const knob = m(new THREE.CylinderGeometry(0.025, 0.028, 0.04, 12), '#e35443', 0.3); knob.rotation.x = Math.PI / 2; knob.position.set(kx, 0.05, 0.29); g.add(knob);
  }
  return g;
}

function makeCrate(itemColor = '#f2d08b') {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.62) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const box = m(new THREE.BoxGeometry(0.58, 0.16, 0.52), '#d4a36e'); box.position.y = 0.08; g.add(box);
  const inner = m(new THREE.BoxGeometry(0.50, 0.06, 0.44), '#a3774a'); inner.position.y = 0.14; g.add(inner);
  for (const [ox, oz] of [[-0.12, -0.08], [0.10, -0.06], [0.0, 0.09]]) {
    const food = m(new THREE.SphereGeometry(0.09, 12, 8), itemColor, 0.42); food.scale.set(1.1, 0.65, 1.0); food.position.set(ox, 0.17, oz); g.add(food);
  }
  return g;
}

function makeBoard() {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.55) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const b = m(new THREE.BoxGeometry(0.54, 0.045, 0.42), '#f2d8ae'); b.position.y = 0.0225; g.add(b);
  const blade = m(new THREE.BoxGeometry(0.22, 0.015, 0.06), '#d6dce0', 0.22); blade.position.set(0.10, 0.055, -0.08); blade.rotation.y = 0.35; g.add(blade);
  return g;
}

function makeSink() {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.28) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const rim = m(new THREE.BoxGeometry(0.62, 0.05, 0.54), '#d8e0e2'); rim.position.y = 0.025; g.add(rim);
  const water = m(new THREE.BoxGeometry(0.48, 0.03, 0.38), '#92d4e8', 0.12); water.position.set(0, 0.042, 0.02); g.add(water);
  const tap = m(new THREE.CylinderGeometry(0.022, 0.026, 0.24, 12), '#dce3e6', 0.18); tap.position.set(0, 0.15, -0.20); g.add(tap);
  return g;
}

function makeTrashBin() {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.48) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const body = m(new THREE.CylinderGeometry(0.21, 0.17, 0.52, 20), '#56a68c', 0.45); body.position.y = 0.26; g.add(body);
  const lid = m(new THREE.CylinderGeometry(0.23, 0.22, 0.06, 20), '#3d826c', 0.4); lid.position.y = 0.54; g.add(lid);
  return g;
}

function makeScene(bgHex = '#dceef8') {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(bgHex);
  scene.environment = envTex;
  scene.environmentIntensity = 0.72;
  const sky = new THREE.HemisphereLight('#fff8ec', '#e5cbb0', 0.96);
  scene.add(sky);
  const sun = new THREE.DirectionalLight('#fff2df', 1.72);
  sun.position.set(8.0, 14.5, 9.5);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.near = 1; sun.shadow.camera.far = 48;
  const sd = 14;
  sun.shadow.camera.left = -sd; sun.shadow.camera.right = sd; sun.shadow.camera.top = sd; sun.shadow.camera.bottom = -sd;
  sun.shadow.bias = -0.0005;
  scene.add(sun);
  return scene;
}

function addMesh(scene, geo, x = 0, y = 0, z = 0, yawDeg = 0) {
  const m = new THREE.Mesh(geo, glazeMat);
  m.position.set(x, y, z);
  m.rotation.y = (yawDeg * Math.PI) / 180;
  m.castShadow = true; m.receiveShadow = true;
  scene.add(m);
  return m;
}

function frameShopCamera(w, h, cols, rows, centerX = 0, centerZ = 0, pad = 1.12) {
  const aspect = w / h;
  const cam = new THREE.PerspectiveCamera(FOV, aspect, 0.2, 80);
  const mapW = cols * TILE * pad;
  const mapH = rows * TILE * pad;
  const vFov = (FOV * Math.PI) / 180;
  const distV = (mapH * Math.sin(PITCH) / 2) / Math.tan(vFov / 2) + (mapH * Math.cos(PITCH) / 2) * 0.45;
  const hFov = 2 * Math.atan(Math.tan(vFov / 2) * aspect);
  const distH = (mapW / 2) / Math.tan(hFov / 2) + 1.25;
  const d = Math.max(distV, distH);
  const tgt = new THREE.Vector3(centerX, 0.42, centerZ);
  cam.position.set(tgt.x, tgt.y + d * Math.sin(PITCH), tgt.z + d * Math.cos(PITCH));
  cam.lookAt(tgt);
  return cam;
}

async function renderShot(scene, cam, w, h, name) {
  renderer.setPixelRatio(1);
  renderer.setSize(w, h, false);
  renderer.render(scene, cam);
  await fetch('/save/' + encodeURIComponent(name), { method: 'POST', body: renderer.domElement.toDataURL('image/png') });
}

function cellToWorld(cx, cz, mapW, mapH) {
  return [(cx + 0.5 - mapW / 2) * TILE, (cz + 0.5 - mapH / 2) * TILE];
}

const [tables, wares, equip, foods, shop15New, shop23New, shop21Live, shop42Live] = await Promise.all([
  loadSharedBundle('redesign/tables'),
  loadSharedBundle('redesign/wares'),
  loadSharedBundle('redesign/equipment'),
  loadSharedBundle('redesign/foods'),
  loadShopGLB('redesign/shops/1-5', '1-5'),
  loadShopGLB('redesign/shops/2-3', '2-3'),
  loadShopGLB('shops/2-1-lite', '2-1'),
  loadShopGLB('shops/4-2-lite', '4-2'),
]);

function mountShopPrefix(scene, shopObj, prefix) {
  for (const [name, mesh] of Object.entries(shopObj.nodes)) {
    if (name === prefix || name.startsWith(prefix + '_')) scene.add(mesh.clone());
  }
}

// FLIPPED 1-5 1F (LOWER half: rows 7..14!)
function populate15A(sc) {
  const W = 16, H = 15;
  const pt = (cx, cz, y = 0) => { const [x, z] = cellToWorld(cx, cz, W, H); return [x, y, z]; };
  // W(3,8) sink, B(4,8) bowl rack, D(5,8) dirty bowls
  const sk = makeSink(); sk.position.set(...pt(3, 8, TOP)); sc.add(sk);
  addMesh(sc, sliceTop(equip.parts.eq_bowl_rack, TOP - 0.01), ...pt(4, 8, 0.0));
  addMesh(sc, wares.parts.ware_soup_bowl_dirty_stack_3, ...pt(5, 8, TOP));
  // Trash bin T(0,8)
  const bin = makeTrashBin(); bin.position.set(...pt(0, 8, 0)); sc.add(bin);
  // Left kitchen run C(0,9), 5(0,10), S(0,11), 4(0,12), S(0,13)
  const bL = makeBoard(); bL.position.set(...pt(0, 9, TOP)); sc.add(bL);
  const c5 = makeCrate('#b86842'); c5.position.set(...pt(0, 10, TOP)); sc.add(c5);
  const p1 = makePot('#58a98a'); p1.position.set(...pt(0, 11, TOP)); sc.add(p1);
  const c4 = makeCrate('#faf7f0'); c4.position.set(...pt(0, 12, TOP)); sc.add(c4);
  const p2 = makePot('#ef7755'); p2.position.set(...pt(0, 13, TOP)); sc.add(p2);
  // Front counter run 1(1,14)C(2,14)2(3,14)S(4,14)3(5,14), L(10,14)
  for (const [cx, col] of [[1, '#fbf4e6'], [3, '#70b868'], [5, '#f2d38a']]) { const c = makeCrate(col); c.position.set(...pt(cx, 14, TOP)); sc.add(c); }
  const bF = makeBoard(); bF.position.set(...pt(2, 14, TOP)); sc.add(bF);
  const pF = makePot('#58a98a'); pF.position.set(...pt(4, 14, TOP)); sc.add(pF);
  addMesh(sc, sliceTop(equip.parts.eq_winter_melon_machine, TOP - 0.01), ...pt(10, 14, 0.0), 180);
  // Islands CS(3..4,10) & SC(3..4,12)
  for (const [cx, cz, kind] of [[3, 10, 'board'], [4, 10, 'pot'], [3, 12, 'pot'], [4, 12, 'board']]) {
    const o = kind === 'pot' ? makePot('#58a98a') : makeBoard();
    o.position.set(...pt(cx, cz, TOP)); sc.add(o);
  }
  // Pass counter foods
  addMesh(sc, foods.parts.dish_wonton_soup, ...pt(7, 8, TOP));
  addMesh(sc, foods.parts.dish_braised_pork_rice, ...pt(7, 10, TOP));
  addMesh(sc, foods.parts.dish_dry_noodles, ...pt(7, 11, TOP));
  addMesh(sc, wares.parts.ware_soup_bowl_stack_4, ...pt(7, 13, TOP));
  // Restock U(15,9) & Host queue H(14,10..13)
  addMesh(sc, equip.parts.eq_storage_rack, ...pt(15, 9, 0.06));
  addMesh(sc, equip.parts.eq_restock_box_drink, ...pt(15, 9, 0.92));
  for (const cz of [10, 11, 12, 13]) addMesh(sc, equip.parts.eq_host_mat, ...pt(14, cz, 0.0));
  addMesh(sc, equip.parts.eq_host_sign, ...pt(14.5, 13.0, 0.0), -18);
  // Tables (flipped!): solo(11,9), round(9,10), solo(11,12)
  addMesh(sc, tables.parts.table_solo, ...pt(11, 9, 0.0));
  addMesh(sc, tables.parts.chair_solo, ...pt(12, 9, 0.0), -90);
  addMesh(sc, foods.parts.dish_wonton_soup, ...pt(11, 9, TABLE_TOP));
  addMesh(sc, tables.parts.table_round_2, ...pt(9, 10, 0.0));
  addMesh(sc, tables.parts.chair_2, ...pt(9, 11, 0.0), 180);
  addMesh(sc, foods.parts.dish_braised_pork_rice, ...pt(9, 10, TABLE_TOP));
  addMesh(sc, tables.parts.table_solo, ...pt(11, 12, 0.0));
  addMesh(sc, tables.parts.chair_solo, ...pt(12, 12, 0.0), -90);
  addMesh(sc, foods.parts.dish_winter_melon_tea, ...pt(11, 12, TABLE_TOP));
  // Chefs & guests
  const ch1 = makeMiniChef('#ef7755'); ch1.position.set(...pt(2, 11, 0)); sc.add(ch1);
  const ch2 = makeMiniChef('#58a98a'); ch2.position.set(...pt(5, 11, 0)); sc.add(ch2);
  const ch3 = makeMiniChef('#f2c048'); ch3.position.set(...pt(12.8, 8.2, 0)); sc.add(ch3); // approaching stairs!
  const g1 = makeMiniGuest('#ef7755', '#523b30'); g1.position.set(...pt(14, 11, 0)); sc.add(g1);
  const g2 = makeMiniGuest('#6da2b5', '#3d2e26'); g2.position.set(...pt(14, 12, 0)); sc.add(g2);
}

// FLIPPED 1-5 2F (UPPER half: rows 0..7!)
function populate15B(sc) {
  const W = 16, H = 15;
  const pt = (cx, cz, y = 0) => { const [x, z] = cellToWorld(cx, cz, W, H); return [x, y, z]; };
  // Cold coolers R(0,4) tofu, R(0,6) cucumber
  addMesh(sc, equip.parts.eq_cooler_tofu, ...pt(0, 4, 0.0), 90);
  addMesh(sc, equip.parts.eq_cooler_cucumber, ...pt(0, 6, 0.0), 90);
  // Cold prep counters C(0,3) & C(0,5) + drink L(15,5)
  addMesh(sc, foods.parts.dish_century_egg_tofu, ...pt(0, 3, TOP));
  addMesh(sc, foods.parts.dish_cold_cucumber, ...pt(0, 5, TOP));
  addMesh(sc, sliceTop(equip.parts.eq_winter_melon_machine, TOP - 0.01), ...pt(15, 5, 0.0), -90);
  // Warehouse racks U(2,1), U(4,1), U(15,1)
  for (const [ux, box] of [[2, equip.parts.eq_restock_box_cucumber], [4, equip.parts.eq_restock_box_tofu], [15, equip.parts.eq_restock_box_drink]]) {
    addMesh(sc, equip.parts.eq_storage_rack, ...pt(ux, 1, 0.06));
    addMesh(sc, box, ...pt(ux, 1, 0.92));
  }
  // Tables (flipped!): long4(7.5,2), long6(3,4), round(12,4)
  addMesh(sc, tables.parts.table_long_4, ...pt(7.5, 2, 0.0));
  for (const cx of [7, 8]) { addMesh(sc, tables.parts.chair_4, ...pt(cx, 1, 0.0), 0); addMesh(sc, tables.parts.chair_4, ...pt(cx, 3, 0.0), 180); }
  addMesh(sc, foods.parts.dish_dry_noodles, ...pt(7.2, 2, TABLE_TOP));
  addMesh(sc, foods.parts.dish_winter_melon_tea, ...pt(7.8, 2, TABLE_TOP));
  addMesh(sc, tables.parts.table_long_6, ...pt(3, 4, 0.0));
  for (const cx of [2, 3, 4]) { addMesh(sc, tables.parts.chair_6, ...pt(cx, 3, 0.0), 0); addMesh(sc, tables.parts.chair_6, ...pt(cx, 5, 0.0), 180); }
  addMesh(sc, foods.parts.dish_wonton_soup, ...pt(2.3, 4, TABLE_TOP));
  addMesh(sc, foods.parts.dish_braised_pork_rice, ...pt(3.0, 4, TABLE_TOP));
  addMesh(sc, foods.parts.dish_cold_cucumber, ...pt(3.7, 4, TABLE_TOP));
  addMesh(sc, tables.parts.table_round_2, ...pt(12, 4, 0.0));
  addMesh(sc, tables.parts.chair_2, ...pt(12, 3, 0.0), 0);
  addMesh(sc, tables.parts.chair_2, ...pt(12, 5, 0.0), 180);
  addMesh(sc, foods.parts.dish_century_egg_tofu, ...pt(12, 4, TABLE_TOP));
  // Staff & seated guests
  const ch = makeMiniChef('#ef7755'); ch.position.set(...pt(10.5, 5.2, 0)); sc.add(ch);
  const g1 = makeMiniGuest('#ef7755', '#422c22'); g1.position.set(...pt(2, 3, 0.06)); sc.add(g1);
  const g2 = makeMiniGuest('#58a98a', '#4d3629'); g2.position.set(...pt(4, 5, 0.06)); sc.add(g2);
  const g3 = makeMiniGuest('#f2c048', '#352620'); g3.position.set(...pt(12, 3, 0.06)); sc.add(g3);
  const g4 = makeMiniGuest('#6da2b5', '#4d3629'); g4.position.set(...pt(7, 1, 0.06)); sc.add(g4);
}

// 2-3 POPULATED
function populate23(sc) {
  const W = 16, H = 8;
  const pt = (cx, cz, y = 0) => { const [x, z] = cellToWorld(cx, cz, W, H); return [x, y, z]; };
  // TWO COMPLETELY UNOBSTRUCTED SCOOTERS centered inside painted road bays (0,2) and (0,4)!
  addMesh(sc, equip.parts.eq_scooter_rider, ...pt(-0.22, 2.0, 0.0), 180);
  addMesh(sc, equip.parts.eq_scooter_parked, ...pt(-0.22, 4.0, 0.0), 0);
  // Central L-island
  addMesh(sc, sliceTop(equip.parts.eq_soy_milk_machine, TOP - 0.01), ...pt(8, 4, 0.0));
  addMesh(sc, foods.parts.dish_soy_milk, ...pt(9, 4, TOP));
  addMesh(sc, sliceTop(equip.parts.eq_black_tea_machine, TOP - 0.01), ...pt(10, 4, 0.0));
  addMesh(sc, wares.parts.ware_paper_bag_open, ...pt(11, 4, TOP));
  for (const cx of [10, 11]) { const gr = makeGriddle(); gr.position.set(...pt(cx, 5, TOP)); sc.add(gr); }
  // Right wall G(15,4), A(15,5), 4(15,6)
  const grR = makeGriddle(); grR.position.set(...pt(15, 4, TOP)); grR.rotation.y = -Math.PI / 2; sc.add(grR);
  addMesh(sc, sliceTop(equip.parts.eq_onigiri_station, TOP - 0.01), ...pt(15, 5, 0.0), -90);
  const cr4 = makeCrate('#efb85b'); cr4.position.set(...pt(15, 6, TOP)); sc.add(cr4);
  // Front counter run 1(7), C(8), 2(9), G(10), 3(11), A(12), C(13) at z=7
  const cr1 = makeCrate('#f4e2bc'); cr1.position.set(...pt(7, 7, TOP)); sc.add(cr1);
  const b1 = makeBoard(); b1.position.set(...pt(8, 7, TOP)); sc.add(b1);
  const cr2 = makeCrate('#73bc6b'); cr2.position.set(...pt(9, 7, TOP)); sc.add(cr2);
  const grF = makeGriddle(); grF.position.set(...pt(10, 7, TOP)); sc.add(grF);
  const cr3 = makeCrate('#faf8f2'); cr3.position.set(...pt(11, 7, TOP)); sc.add(cr3);
  addMesh(sc, sliceTop(equip.parts.eq_onigiri_station, TOP - 0.01), ...pt(12, 7, 0.0));
  const b2 = makeBoard(); b2.position.set(...pt(13, 7, TOP)); sc.add(b2);
  // Trash bin T(5,6) & tray return D(6,6)
  const bin = makeTrashBin(); bin.position.set(...pt(5, 6, 0.0)); sc.add(bin);
  addMesh(sc, wares.parts.ware_tray_large, ...pt(6, 6, TOP));
  // Round 2P tables (7,2) and (12,2)
  for (const tx of [7, 12]) {
    addMesh(sc, tables.parts.table_round_2, ...pt(tx, 2, 0.0));
    addMesh(sc, tables.parts.chair_2, ...pt(tx - 1, 2, 0.0), 90);
    addMesh(sc, tables.parts.chair_2, ...pt(tx + 1, 2, 0.0), -90);
  }
  addMesh(sc, foods.parts.dish_rice_ball, ...pt(7, 2, TABLE_TOP));
  addMesh(sc, foods.parts.dish_sandwich, ...pt(12, 2, TABLE_TOP));
  addMesh(sc, foods.parts.dish_egg_crepe, ...pt(9.3, 4, TOP + 0.01));
  // Chefs & guests
  const ch1 = makeMiniChef('#62b2de'); ch1.position.set(...pt(13, 5, 0)); sc.add(ch1);
  const ch2 = makeMiniChef('#e35443'); ch2.position.set(...pt(6, 4, 0)); sc.add(ch2);
  const ch3 = makeMiniChef('#f6c543'); ch3.position.set(...pt(2.0, 5.2, 0)); sc.add(ch3);
  const g1 = makeMiniGuest('#e35443', '#422c22'); g1.position.set(...pt(6, 2, 0.05)); sc.add(g1);
  const g2 = makeMiniGuest('#62b2de', '#382820'); g2.position.set(...pt(13, 2, 0.05)); sc.add(g2);
}

// ── 1) 1-5 1F (LOWER half: centerZ = +3.5*TILE) & 2F (UPPER half: centerZ = -3.5*TILE) ──
const zones15 = [
  ['1-5_1F', 'shop_1-5_a', 16.5, 8.8, 0, 3.35 * TILE, populate15A, '#efe7d6'],
  ['1-5_2F', 'shop_1-5_b', 16.5, 8.8, 0, -3.55 * TILE, populate15B, '#cde8f7'],
];
for (const [label, prefix, cols, rows, cx, cz, popFn, bg] of zones15) {
  for (const mode of ['empty', 'pop']) {
    const sc = makeScene(bg);
    mountShopPrefix(sc, shop15New, prefix);
    if (mode === 'pop') popFn(sc);
    for (const [w, h] of [[844, 390], [667, 325]]) {
      const cam = frameShopCamera(w, h, cols, rows, cx, cz, 1.15);
      await renderShot(sc, cam, w, h, label + '_' + mode + '_' + w + 'x' + h + '.png');
    }
  }
}

// ── 2) 2-3 empty & pop ──
for (const mode of ['empty', 'pop']) {
  const sc = makeScene('#dfedf5');
  mountShopPrefix(sc, shop23New, 'shop_2-3');
  if (mode === 'pop') populate23(sc);
  for (const [w, h] of [[844, 390], [667, 325]]) {
    const cam = frameShopCamera(w, h, 17.5, 8.8, -0.95, 0.0, 1.15);
    await renderShot(sc, cam, w, h, '2-3_' + mode + '_' + w + 'x' + h + '.png');
  }
}

// ── 3) Live shipped 2-1 & 4-2 for side-by-side richness comparison! ──
for (const [label, shopObj, prefix, cols, rows] of [
  ['live_2-1', shop21Live, 'shop_2-1', 10.6, 7.6],
  ['live_4-2', shop42Live, 'shop_4-2', 13.4, 9.4],
]) {
  const sc = makeScene('#eee5d4');
  mountShopPrefix(sc, shopObj, prefix);
  for (const [w, h] of [[844, 390], [667, 325]]) {
    const cam = frameShopCamera(w, h, cols, rows, 0, 0, 1.13);
    await renderShot(sc, cam, w, h, label + '_' + w + 'x' + h + '.png');
  }
}

// ── 4) Zoomed Closeups: 1-5 UP stairs, 1-5 DOWN stairwell, 1-5 VV arrows, 2-3 Hero signs + motorcycles! ──
{
  // 1F UP stairs closeup (straight slightly elevated angle showing risers climbing INTO wall + glowing 2F light!)
  const sc = makeScene('#efe7d6');
  mountShopPrefix(sc, shop15New, 'shop_1-5_a');
  const c = new THREE.PerspectiveCamera(34, 4 / 3, 0.1, 40);
  c.position.set(3.4, 3.0, 3.8);
  c.lookAt(3.75, 0.72, -0.6);
  await renderShot(sc, c, 720, 540, 'zoom_1-5_1F_up_stairs.png');

  // 1F VV UP arrow closeup
  const c2 = new THREE.PerspectiveCamera(32, 4 / 3, 0.1, 40);
  c2.position.set(-4.3, 2.2, 2.8);
  c2.lookAt(-4.5, 0.85, -0.35);
  await renderShot(sc, c2, 720, 540, 'zoom_1-5_1F_dumbwaiter_up.png');
}
{
  // 2F DOWN stairwell void closeup (looking down from 2F into opening seeing 1F warm tiles below!)
  const sc = makeScene('#cde8f7');
  mountShopPrefix(sc, shop15New, 'shop_1-5_b');
  const c = new THREE.PerspectiveCamera(36, 4 / 3, 0.1, 40);
  c.position.set(3.4, 3.8, 3.4);
  c.lookAt(3.75, -0.35, -0.15);
  await renderShot(sc, c, 720, 540, 'zoom_1-5_2F_down_stairs.png');

  // 2F VV DOWN arrow closeup
  const c2 = new THREE.PerspectiveCamera(32, 4 / 3, 0.1, 40);
  c2.position.set(-4.3, 2.2, 2.8);
  c2.lookAt(-4.5, 0.65, -0.35);
  await renderShot(sc, c2, 720, 540, 'zoom_1-5_2F_dumbwaiter_down.png');
}
{
  // 2-3 Arcade + Scooters + Giant Soy Milk Cup Sign closeup!
  const sc = makeScene('#dfedf5');
  mountShopPrefix(sc, shop23New, 'shop_2-3');
  populate23(sc);
  const c = new THREE.PerspectiveCamera(38, 4 / 3, 0.1, 40);
  c.position.set(-9.4, 4.4, 5.2);
  c.lookAt(-4.9, 1.0, -0.6);
  await renderShot(sc, c, 720, 540, 'zoom_2-3_arcade_scooters_hero.png');
}

window.__DONE = true;
</script>
</body>
</html>`;

const server = http.createServer((req, res) => {
  const url = (req.url || '/').split('?')[0];
  if (url === '/favicon.ico') { res.writeHead(204); res.end(); return; }
  if (url === '/' || url === '/index.html') { res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); res.end(HTML); return; }
  if (url.startsWith('/save/')) {
    const fname = path.basename(decodeURIComponent(url.slice(6)));
    const chunks = [];
    req.on('data', (c) => chunks.push(c));
    req.on('end', () => {
      const b64 = Buffer.concat(chunks).toString('utf8').replace(/^data:image\/png;base64,/, '');
      fs.writeFileSync(path.join(OUT_RAW, fname), Buffer.from(b64, 'base64'));
      res.writeHead(200); res.end('ok');
    });
    return;
  }
  let fp;
  if (url.startsWith('/nm/')) fp = path.join(NODE_MODS, url.slice(4));
  else if (url.startsWith('/glb/')) fp = path.join(ROOT, 'assets/glb', url.slice(5));
  else { res.writeHead(404); res.end('not found'); return; }
  if (!fs.existsSync(fp)) { console.error('404:', fp); res.writeHead(404); res.end('404'); return; }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(fp)] || 'application/octet-stream' });
  fs.createReadStream(fp).pipe(res);
});

await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
const chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const browser = await chromium.launch({
  executablePath: fs.existsSync(chrome) ? chrome : undefined,
  headless: true,
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'],
});
const page = await browser.newPage({ viewport: { width: 900, height: 600 } });
page.on('console', (m) => { if (m.type() === 'error' || m.text().startsWith('Loaded shop')) console.log('[browser]', m.text()); });
page.on('pageerror', (e) => console.error('[pageerror]', e.message));
await page.goto(`http://127.0.0.1:${port}/`, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => window.__DONE === true, null, { timeout: 180000 });
await browser.close();
server.close();
console.log('Rendered pilot v2 shots to', OUT_RAW, 'count=', fs.readdirSync(OUT_RAW).length);
