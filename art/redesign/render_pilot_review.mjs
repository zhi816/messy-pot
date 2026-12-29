// Headless WebGL Three.js renderer for the pilot redesign review:
//   - 4 fixed shared objects (closeup 3/4 + top-down)
//   - Redesign 1-5 (1F + 2F): EMPTY and POPULATED at 844x390 and 667x325
//   - Redesign 2-3: EMPTY and POPULATED at 844x390 and 667x325
//   - Live shipped 1-5-lite.glb (1F + 2F) and 2-1-lite.glb for honest side-by-side comparison!
//
// Run: node art/redesign/render_pilot_review.mjs [roundLabel]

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

const ROUND = process.argv[2] || 'pilot1';
const OUT_RAW = path.join('/tmp/pilot-renders', ROUND);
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
<style>html,body,canvas{margin:0;padding:0;overflow:hidden;background:#efe6d4;}</style>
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

const DARK = [0.68, 0.51, 0.46];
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
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.64, metalness: 0, side: THREE.DoubleSide });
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
  vertexColors: true,
  roughness: 0.12,
  transparent: true,
  opacity: 0.22,
  depthWrite: false,
  side: THREE.DoubleSide,
});

const shadeMat = new THREE.ShaderMaterial({
  transparent: true,
  depthWrite: false,
  polygonOffset: true,
  polygonOffsetFactor: -1,
  side: THREE.DoubleSide,
  vertexShader:
    'attribute vec3 color; varying float a; void main() { a = 1. - color.r; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: 'varying float a; void main() { gl_FragColor = vec4(.34, .20, .13, a * a * .34); }',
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

// Load redesign shared bundle (parent node with userData -> child Mesh)
async function loadSharedBundle(urlBase) {
  const [gltf, book] = await Promise.all([
    loader.loadAsync('/glb/' + urlBase + '.glb'),
    fetch('/glb/' + urlBase.replace(/-lite$/, '') + '.json').then((r) => r.json()),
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

// Load shop GLB (live meshopt or redesign uncompressed — handles BOTH direct Mesh nodes AND parent Group nodes!)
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
    // Live meshopt GLBs attach the name on parent Group while child Mesh is unnamed (or vice versa),
    // AND gltfpack KHR_mesh_quantization stores scale/offset in obj.matrixWorld!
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
  console.log('Loaded shop', urlBase, 'nodes:', Object.keys(nodes));
  return { nodes, book, shop };
}

// Slice geometry keeping only triangles whose centroid y >= minY (for placing tabletop gear cleanly on continuous counters!)
function sliceTop(srcGeo, minY) {
  const pos = srcGeo.attributes.position;
  const nrm = srcGeo.attributes.normal;
  const col = srcGeo.attributes.color;
  const gl = srcGeo.attributes.gloss;
  const idx = srcGeo.index;
  const outIdx = [];
  const count = idx ? idx.count : pos.count;
  for (let t = 0; t < count; t += 3) {
    const a = idx ? idx.getX(t) : t;
    const b = idx ? idx.getX(t + 1) : t + 1;
    const c = idx ? idx.getX(t + 2) : t + 2;
    const cy = (pos.getY(a) + pos.getY(b) + pos.getY(c)) / 3;
    if (cy >= minY) outIdx.push(a, b, c);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', pos.clone());
  if (nrm) g.setAttribute('normal', nrm.clone());
  if (col) g.setAttribute('color', col.clone());
  if (gl) g.setAttribute('gloss', gl.clone());
  g.setIndex(outIdx);
  return g;
}

// Load live tools.glb (sink, crate, board, bin)
async function loadTools() {
  const [gltf, book] = await Promise.all([
    loader.loadAsync('/glb/shops/tools.glb'),
    fetch('/glb/shops/tools.json').then((r) => r.json()),
  ]);
  const table = makeTable(book);
  const parts = {};
  gltf.scene.traverse((obj) => {
    if (!(obj instanceof THREE.Mesh)) return;
    const name = obj.name || obj.parent?.name || '';
    if (name) parts[name] = decodeGeometry(obj.geometry, table);
  });
  return parts;
}

// Load live dolls-lite.glb (cute stylized chefs!) using dolls.json
async function loadSimpleChars(glbPath, jsonPath) {
  try {
    const [gltf, book] = await Promise.all([
      loader.loadAsync('/glb/' + glbPath),
      fetch('/glb/' + jsonPath).then((r) => r.json()),
    ]);
    return { gltf, book };
  } catch (e) {
    console.warn('char load fallback:', glbPath, e);
    return null;
  }
}

// Cute backup clay-toy chef figure matching game proportions (used cleanly if dolls JSON schema differs)
function makeMiniChef(hatColor = '#f4ede0', accent = '#d9634c', shirt = '#f7f3eb') {
  const grp = new THREE.Group();
  const mk = (geo, hex, rough = 0.55) => {
    const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: hex, roughness: rough }));
    m.castShadow = true; m.receiveShadow = true; return m;
  };
  const body = mk(new THREE.CapsuleGeometry(0.145, 0.14, 8, 16), shirt);
  body.position.y = 0.23; grp.add(body);
  const apron = mk(new THREE.BoxGeometry(0.22, 0.20, 0.16), accent);
  apron.position.set(0, 0.20, 0.08); grp.add(apron);
  const head = mk(new THREE.SphereGeometry(0.17, 20, 14), '#f8dfca', 0.42);
  head.position.y = 0.50; grp.add(head);
  // Eyes
  for (const sx of [-1, 1]) {
    const eye = mk(new THREE.SphereGeometry(0.022, 10, 8), '#2b201c', 0.25);
    eye.position.set(sx * 0.06, 0.49, 0.155); grp.add(eye);
    const cheek = mk(new THREE.SphereGeometry(0.028, 10, 8), '#ef9d8c', 0.65);
    cheek.scale.set(1.2, 0.7, 0.4); cheek.position.set(sx * 0.105, 0.46, 0.14); grp.add(cheek);
  }
  // Puffy chef hat
  const hatBand = mk(new THREE.CylinderGeometry(0.155, 0.15, 0.08, 18), hatColor);
  hatBand.position.y = 0.63; grp.add(hatBand);
  const hatTop = mk(new THREE.SphereGeometry(0.175, 18, 12), hatColor);
  hatTop.scale.set(1.0, 0.75, 1.0); hatTop.position.y = 0.71; grp.add(hatTop);
  return grp;
}

function makeMiniGuest(coat = '#6893a6', hair = '#523b30') {
  const grp = new THREE.Group();
  const mk = (geo, hex, rough = 0.55) => {
    const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: hex, roughness: rough }));
    m.castShadow = true; m.receiveShadow = true; return m;
  };
  const body = mk(new THREE.CapsuleGeometry(0.125, 0.12, 8, 14), coat);
  body.position.y = 0.21; grp.add(body);
  const head = mk(new THREE.SphereGeometry(0.145, 18, 12), '#f6dcc4', 0.44);
  head.position.y = 0.45; grp.add(head);
  const cap = mk(new THREE.SphereGeometry(0.152, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.58), hair);
  cap.position.y = 0.47; grp.add(cap);
  for (const sx of [-1, 1]) {
    const eye = mk(new THREE.SphereGeometry(0.018, 8, 8), '#2c201b', 0.25);
    eye.position.set(sx * 0.05, 0.44, 0.132); grp.add(eye);
  }
  return grp;
}

// Crisp tabletop station helpers (pots, wok, griddle, trash bin, ingredient crates) — distinct from shop base!
function makePot(hexBody = '#4f998f') {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.35) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const burner = m(new THREE.CylinderGeometry(0.24, 0.26, 0.06, 20), '#3a3836', 0.5); burner.position.y = 0.03; g.add(burner);
  const pot = m(new THREE.CylinderGeometry(0.21, 0.19, 0.22, 24), hexBody, 0.28); pot.position.y = 0.17; g.add(pot);
  const broth = m(new THREE.CylinderGeometry(0.18, 0.18, 0.03, 20), '#d9a452', 0.22); broth.position.y = 0.27; g.add(broth);
  const rim = m(new THREE.TorusGeometry(0.21, 0.016, 8, 24), '#d8d5cc', 0.25); rim.rotation.x = Math.PI / 2; rim.position.y = 0.28; g.add(rim);
  for (const sx of [-1, 1]) {
    const h = m(new THREE.BoxGeometry(0.08, 0.03, 0.10), '#33312e', 0.5); h.position.set(sx * 0.23, 0.22, 0); g.add(h);
  }
  return g;
}

function makeGriddle() {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.35) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const base = m(new THREE.BoxGeometry(0.66, 0.10, 0.56), '#c9c8c2', 0.32); base.position.y = 0.05; g.add(base);
  const plate = m(new THREE.BoxGeometry(0.58, 0.04, 0.46), '#353433', 0.28); plate.position.set(0, 0.11, -0.02); g.add(plate);
  const guard = m(new THREE.BoxGeometry(0.62, 0.08, 0.03), '#b4b4ae', 0.3); guard.position.set(0, 0.14, -0.25); g.add(guard);
  for (const kx of [-0.18, 0, 0.18]) {
    const knob = m(new THREE.CylinderGeometry(0.025, 0.028, 0.04, 12), '#d95343', 0.3); knob.rotation.x = Math.PI / 2; knob.position.set(kx, 0.05, 0.29); g.add(knob);
  }
  return g;
}

function makeCrate(itemColor = '#e2be7b') {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.65) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const box = m(new THREE.BoxGeometry(0.58, 0.16, 0.52), '#a57249'); box.position.y = 0.08; g.add(box);
  const inner = m(new THREE.BoxGeometry(0.50, 0.06, 0.44), '#6d472c'); inner.position.y = 0.14; g.add(inner);
  for (const [ox, oz] of [[-0.12, -0.08], [0.10, -0.06], [0.0, 0.09]]) {
    const food = m(new THREE.SphereGeometry(0.09, 12, 8), itemColor, 0.45); food.scale.set(1.1, 0.65, 1.0); food.position.set(ox, 0.17, oz); g.add(food);
  }
  return g;
}

function makeBoard() {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.55) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const b = m(new THREE.BoxGeometry(0.54, 0.045, 0.42), '#e3c497'); b.position.y = 0.0225; g.add(b);
  const blade = m(new THREE.BoxGeometry(0.22, 0.015, 0.06), '#cfd4d8', 0.22); blade.position.set(0.10, 0.055, -0.08); blade.rotation.y = 0.35; g.add(blade);
  const handle = m(new THREE.CylinderGeometry(0.018, 0.018, 0.10, 10), '#5d4030'); handle.rotation.z = Math.PI / 2; handle.position.set(0.24, 0.055, -0.13); handle.rotation.y = 0.35; g.add(handle);
  return g;
}

function makeSink() {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.28) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const rim = m(new THREE.BoxGeometry(0.62, 0.05, 0.54), '#cfd6d8'); rim.position.y = 0.025; g.add(rim);
  const water = m(new THREE.BoxGeometry(0.48, 0.03, 0.38), '#92cbe0', 0.12); water.position.set(0, 0.042, 0.02); g.add(water);
  const tap = m(new THREE.CylinderGeometry(0.022, 0.026, 0.24, 12), '#d8dfe2', 0.18); tap.position.set(0, 0.15, -0.20); g.add(tap);
  const spout = m(new THREE.CylinderGeometry(0.018, 0.018, 0.14, 10), '#d8dfe2', 0.18); spout.rotation.x = Math.PI / 2; spout.position.set(0, 0.26, -0.13); g.add(spout);
  return g;
}

function makeTrashBin() {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.5) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const body = m(new THREE.CylinderGeometry(0.21, 0.17, 0.52, 20), '#2d7a70', 0.45); body.position.y = 0.26; g.add(body);
  const lid = m(new THREE.CylinderGeometry(0.23, 0.22, 0.06, 20), '#1f5952', 0.4); lid.position.y = 0.54; g.add(lid);
  return g;
}

function makeScene(bgHex = '#efe6d4') {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(bgHex);
  scene.environment = envTex;
  scene.environmentIntensity = 0.72;
  const sky = new THREE.HemisphereLight('#fff4e6', '#e2c09a', 0.92);
  scene.add(sky);
  const sun = new THREE.DirectionalLight('#fff0dc', 1.82);
  sun.position.set(8.0, 14.5, 9.5);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.near = 1;
  sun.shadow.camera.far = 48;
  const sd = 14;
  sun.shadow.camera.left = -sd; sun.shadow.camera.right = sd;
  sun.shadow.camera.top = sd; sun.shadow.camera.bottom = -sd;
  sun.shadow.bias = -0.0005;
  scene.add(sun);
  return scene;
}

function addMesh(scene, geo, x = 0, y = 0, z = 0, yawDeg = 0, scale = 1) {
  const m = new THREE.Mesh(geo, glazeMat);
  m.position.set(x, y, z);
  m.rotation.y = (yawDeg * Math.PI) / 180;
  m.scale.setScalar(scale);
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
  const dataUrl = renderer.domElement.toDataURL('image/png');
  await fetch('/save/' + encodeURIComponent(name), { method: 'POST', body: dataUrl });
}

function cellToWorld(cx, cz, mapW, mapH) {
  return [(cx + 0.5 - mapW / 2) * TILE, (cz + 0.5 - mapH / 2) * TILE];
}

// Load all bundles
const [tables, wares, equip, foods, shop15New, shop23New, shop15Live, shop21Live] = await Promise.all([
  loadSharedBundle('redesign/tables'),
  loadSharedBundle('redesign/wares'),
  loadSharedBundle('redesign/equipment'),
  loadSharedBundle('redesign/foods'),
  loadShopGLB('redesign/shops/1-5', '1-5'),
  loadShopGLB('redesign/shops/2-3', '2-3'),
  loadShopGLB('shops/1-5-lite', '1-5'),
  loadShopGLB('shops/2-1-lite', '2-1'),
]);

// ── 1) Shared 4-fix closeups (crisp 640x480 studio shots: 3/4 + top-down!) ──
const fixes = [
  ['fix_rice_ball', foods.parts.dish_rice_ball, 0.62, 0.28],
  ['fix_egg_crepe', foods.parts.dish_egg_crepe, 0.62, 0.24],
  ['fix_bowl_rack', equip.parts.eq_bowl_rack, 1.38, 0.85],
  ['fix_soup_bowl', wares.parts.ware_soup_bowl, 0.56, 0.24],
  ['fix_soup_bowl_dirty', wares.parts.ware_soup_bowl_dirty, 0.56, 0.24],
  ['fix_wonton_soup', foods.parts.dish_wonton_soup, 0.56, 0.24],
  ['fix_bowl_stack4', wares.parts.ware_soup_bowl_stack_4, 0.62, 0.34],
];
for (const [id, geo, d, yTgt] of fixes) {
  if (!geo) { console.error('Missing part:', id); continue; }
  const sc = makeScene('#f7f2e8');
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(6, 6), new THREE.MeshStandardMaterial({ color: '#e8dfd0', roughness: 0.9 }));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; sc.add(floor);
  addMesh(sc, geo, 0, 0, 0, id.includes('rack') ? 0 : 18);
  // 3/4 view
  const c1 = new THREE.PerspectiveCamera(34, 4 / 3, 0.05, 20);
  c1.position.set(d * 0.45, yTgt + d * 0.62, d * 1.12);
  c1.lookAt(0, yTgt * 0.45, 0);
  await renderShot(sc, c1, 640, 480, id + '_34.png');
  // Top-down game angle
  const c2 = new THREE.PerspectiveCamera(32, 4 / 3, 0.05, 20);
  c2.position.set(0, yTgt + d * 1.12, d * 0.65);
  c2.lookAt(0, yTgt * 0.35, 0);
  await renderShot(sc, c2, 640, 480, id + '_top.png');
}

// Helper to add a zone group from a loaded shop GLB
function mountShopPrefix(scene, shopObj, prefix) {
  for (const [name, mesh] of Object.entries(shopObj.nodes)) {
    if (name === prefix || name.startsWith(prefix + '_')) {
      scene.add(mesh.clone());
    }
  }
}

// Helper to populate 1-5 1F (map 16x15, zone 0)
function populate15A(sc) {
  const W = 16, H = 15;
  const pt = (cx, cz, y = 0) => { const [x, z] = cellToWorld(cx, cz, W, H); return [x, y, z]; };
  // Crates along back counter (1..5, 0)
  for (const [cx, col] of [[1, '#f4ebd8'], [3, '#6da560'], [5, '#e8d090']]) {
    const c = makeCrate(col); c.position.set(...pt(cx, 0, TOP)); sc.add(c);
  }
  const b1 = makeBoard(); b1.position.set(...pt(2, 0, TOP)); sc.add(b1);
  const p1 = makePot('#3f8778'); p1.position.set(...pt(4, 0, TOP)); sc.add(p1);
  // Left wall counters: S(0,1), 4(0,2), S(0,3), 5(0,4), C(0,5), T(0,6)
  for (const cz of [1, 3]) { const p = makePot('#4b8f82'); p.position.set(...pt(0, cz, TOP)); sc.add(p); }
  const cr4 = makeCrate('#f5f1e8'); cr4.position.set(...pt(0, 2, TOP)); sc.add(cr4);
  const cr5 = makeCrate('#8c5338'); cr5.position.set(...pt(0, 4, TOP)); sc.add(cr5);
  const bl = makeBoard(); bl.position.set(...pt(0, 5, TOP)); sc.add(bl);
  const bin = makeTrashBin(); bin.position.set(...pt(0, 6, 0)); sc.add(bin);
  // Islands SC(3..4,2) & CS(3..4,4)
  for (const [cx, cz, kind] of [[3, 2, 'pot'], [4, 2, 'board'], [3, 4, 'board'], [4, 4, 'pot']]) {
    const o = kind === 'pot' ? makePot('#3f8778') : makeBoard();
    o.position.set(...pt(cx, cz, TOP)); sc.add(o);
  }
  // Sink W(3,6), Bowl rack B(4,6) (top only on bench!), Dirty return D(5,6)
  const sk = makeSink(); sk.position.set(...pt(3, 6, TOP)); sc.add(sk);
  addMesh(sc, sliceTop(equip.parts.eq_bowl_rack, TOP - 0.01), ...pt(4, 6, 0.0));
  addMesh(sc, wares.parts.ware_soup_bowl_dirty_stack_3, ...pt(5, 6, TOP));
  // Pass counter foods
  addMesh(sc, foods.parts.dish_wonton_soup, ...pt(7, 1, TOP));
  addMesh(sc, foods.parts.dish_braised_pork_rice, ...pt(7, 3, TOP));
  addMesh(sc, foods.parts.dish_dry_noodles, ...pt(7, 4, TOP));
  addMesh(sc, wares.parts.ware_soup_bowl_stack_4, ...pt(7, 6, TOP));
  // Drink dispenser L(10,0) (top portion seated on bench)
  addMesh(sc, sliceTop(equip.parts.eq_winter_melon_machine, TOP - 0.01), ...pt(10, 0, 0.0));
  // Warehouse rack + restock box at U(15,5)
  addMesh(sc, equip.parts.eq_storage_rack, ...pt(15, 5, 0.08));
  addMesh(sc, equip.parts.eq_restock_box_drink, ...pt(15, 5, 0.94));
  // Host waiting mat + sign H(14,1..4)
  for (const cz of [1, 2, 3, 4]) addMesh(sc, equip.parts.eq_host_mat, ...pt(14, cz, 0.0));
  addMesh(sc, equip.parts.eq_host_sign, ...pt(14.55, 1.0, 0.0), -18);
  // 1F Tables & Chairs: solo(11,2), round(9,4), solo(11,5)
  addMesh(sc, tables.parts.table_solo, ...pt(11, 2, 0.0));
  addMesh(sc, tables.parts.chair_solo, ...pt(12, 2, 0.0), -90);
  addMesh(sc, foods.parts.dish_wonton_soup, ...pt(11, 2, TABLE_TOP));
  addMesh(sc, tables.parts.table_round_2, ...pt(9, 4, 0.0));
  addMesh(sc, tables.parts.chair_2, ...pt(9, 3, 0.0), 0);
  addMesh(sc, foods.parts.dish_braised_pork_rice, ...pt(9, 4, TABLE_TOP));
  addMesh(sc, tables.parts.table_solo, ...pt(11, 5, 0.0));
  addMesh(sc, tables.parts.chair_solo, ...pt(10, 5, 0.0), 90);
  addMesh(sc, tables.parts.chair_solo, ...pt(12, 5, 0.0), -90);
  addMesh(sc, foods.parts.dish_winter_melon_tea, ...pt(11, 5, TABLE_TOP));
  // Chefs & waiting guests
  const ch1 = makeMiniChef('#fbf6ee', '#c95c48'); ch1.position.set(...pt(2, 2, 0)); sc.add(ch1);
  const ch2 = makeMiniChef('#fbf6ee', '#3f8778'); ch2.position.set(...pt(5, 3, 0)); sc.add(ch2);
  const ch3 = makeMiniChef('#fbf6ee', '#d9a441'); ch3.position.set(...pt(10, 2, 0)); sc.add(ch3);
  const g1 = makeMiniGuest('#d87862', '#4c352a'); g1.position.set(...pt(14, 2, 0)); sc.add(g1);
  const g2 = makeMiniGuest('#6a98a4', '#382a24'); g2.position.set(...pt(14, 3, 0)); sc.add(g2);
  const g3 = makeMiniGuest('#84a46a', '#523a2c'); g3.position.set(...pt(9, 3, 0.08)); sc.add(g3);
}

// Helper to populate 1-5 2F (map 16x15, zone 1)
function populate15B(sc) {
  const W = 16, H = 15;
  const pt = (cx, cz, y = 0) => { const [x, z] = cellToWorld(cx, cz, W, H); return [x, y, z]; };
  // Cold coolers R(0,8) cucumber & R(0,10) tofu (freestanding floor-level!)
  addMesh(sc, equip.parts.eq_cooler_cucumber, ...pt(0, 8, 0.0), 90);
  addMesh(sc, equip.parts.eq_cooler_tofu, ...pt(0, 10, 0.0), 90);
  // Cold prep counters C(0,9) & C(0,11)
  addMesh(sc, foods.parts.dish_cold_cucumber, ...pt(0, 9, TOP));
  addMesh(sc, foods.parts.dish_century_egg_tofu, ...pt(0, 11, TOP));
  // Drink bar L(15,9)
  addMesh(sc, sliceTop(equip.parts.eq_winter_melon_machine, TOP - 0.01), ...pt(15, 9, 0.0), -90);
  // Warehouse racks + restock boxes U(2,13), U(4,13), U(15,13)
  for (const [ux, box] of [[2, equip.parts.eq_restock_box_cucumber], [4, equip.parts.eq_restock_box_tofu], [15, equip.parts.eq_restock_box_drink]]) {
    addMesh(sc, equip.parts.eq_storage_rack, ...pt(ux, 13, 0.08));
    addMesh(sc, box, ...pt(ux, 13, 0.94));
  }
  // 2F Tables: long6(2..4, 10), round(12,10), long4(7..8, 12)
  addMesh(sc, tables.parts.table_long_6, ...pt(3, 10, 0.0));
  for (const cx of [2, 3, 4]) {
    addMesh(sc, tables.parts.chair_6, ...pt(cx, 9, 0.0), 0);
    addMesh(sc, tables.parts.chair_6, ...pt(cx, 11, 0.0), 180);
  }
  addMesh(sc, foods.parts.dish_wonton_soup, ...pt(2.3, 10, TABLE_TOP));
  addMesh(sc, foods.parts.dish_braised_pork_rice, ...pt(3.0, 10, TABLE_TOP));
  addMesh(sc, foods.parts.dish_cold_cucumber, ...pt(3.7, 10, TABLE_TOP));
  addMesh(sc, tables.parts.table_round_2, ...pt(12, 10, 0.0));
  addMesh(sc, tables.parts.chair_2, ...pt(12, 9, 0.0), 0);
  addMesh(sc, tables.parts.chair_2, ...pt(12, 11, 0.0), 180);
  addMesh(sc, foods.parts.dish_century_egg_tofu, ...pt(12, 10, TABLE_TOP));
  addMesh(sc, tables.parts.table_long_4, ...pt(7.5, 12, 0.0));
  for (const cx of [7, 8]) {
    addMesh(sc, tables.parts.chair_4, ...pt(cx, 11, 0.0), 0);
    addMesh(sc, tables.parts.chair_4, ...pt(cx, 13, 0.0), 180);
  }
  addMesh(sc, foods.parts.dish_dry_noodles, ...pt(7.2, 12, TABLE_TOP));
  addMesh(sc, foods.parts.dish_winter_melon_tea, ...pt(7.8, 12, TABLE_TOP));
  // Staff & seated guests
  const ch = makeMiniChef('#fbf6ee', '#c95c48'); ch.position.set(...pt(6, 9.5, 0)); sc.add(ch);
  const g1 = makeMiniGuest('#cf7058', '#3c2a22'); g1.position.set(...pt(2, 9, 0.06)); sc.add(g1);
  const g2 = makeMiniGuest('#5c8ea4', '#4d3629'); g2.position.set(...pt(4, 11, 0.06)); sc.add(g2);
  const g3 = makeMiniGuest('#9ab062', '#352620'); g3.position.set(...pt(12, 9, 0.06)); sc.add(g3);
  const g4 = makeMiniGuest('#d9a44b', '#4d3629'); g4.position.set(...pt(7, 11, 0.06)); sc.add(g4);
}

// Helper to populate 2-3 (map 16x8)
function populate23(sc) {
  const W = 16, H = 8;
  const pt = (cx, cz, y = 0) => { const [x, z] = cellToWorld(cx, cz, W, H); return [x, y, z]; };
  // Curbside scooters parked cleanly in sunlit painted bays (0,2) and (0,4)!
  addMesh(sc, equip.parts.eq_scooter_rider, ...pt(-0.26, 2.0, 0.0), 180);
  addMesh(sc, equip.parts.eq_scooter_parked, ...pt(-0.26, 4.0, 0.0), 0);
  // Central L-island: L(8,4), =(9,4), M(10,4), =(11,4), GG(10..11,5)
  addMesh(sc, sliceTop(equip.parts.eq_soy_milk_machine, TOP - 0.01), ...pt(8, 4, 0.0));
  addMesh(sc, foods.parts.dish_soy_milk, ...pt(9, 4, TOP));
  addMesh(sc, sliceTop(equip.parts.eq_black_tea_machine, TOP - 0.01), ...pt(10, 4, 0.0));
  addMesh(sc, wares.parts.ware_paper_bag_open, ...pt(11, 4, TOP));
  for (const cx of [10, 11]) { const gr = makeGriddle(); gr.position.set(...pt(cx, 5, TOP)); sc.add(gr); }
  // Right wall G(15,4), A(15,5), 4(15,6)
  const grR = makeGriddle(); grR.position.set(...pt(15, 4, TOP)); grR.rotation.y = -Math.PI / 2; sc.add(grR);
  addMesh(sc, sliceTop(equip.parts.eq_onigiri_station, TOP - 0.01), ...pt(15, 5, 0.0), -90);
  const cr4 = makeCrate('#e8b25a'); cr4.position.set(...pt(15, 6, TOP)); sc.add(cr4);
  // Front counter run 1(7), C(8), 2(9), G(10), 3(11), A(12), C(13) at z=7
  const cr1 = makeCrate('#ebd6b0'); cr1.position.set(...pt(7, 7, TOP)); sc.add(cr1);
  const b1 = makeBoard(); b1.position.set(...pt(8, 7, TOP)); sc.add(b1);
  const cr2 = makeCrate('#6fae56'); cr2.position.set(...pt(9, 7, TOP)); sc.add(cr2);
  const grF = makeGriddle(); grF.position.set(...pt(10, 7, TOP)); sc.add(grF);
  const cr3 = makeCrate('#f7f4ec'); cr3.position.set(...pt(11, 7, TOP)); sc.add(cr3);
  addMesh(sc, sliceTop(equip.parts.eq_onigiri_station, TOP - 0.01), ...pt(12, 7, 0.0));
  const b2 = makeBoard(); b2.position.set(...pt(13, 7, TOP)); sc.add(b2);
  // Trash bin T(5,6) & return D(6,6)
  const bin = makeTrashBin(); bin.position.set(...pt(5, 6, 0.0)); sc.add(bin);
  addMesh(sc, wares.parts.ware_tray_large, ...pt(6, 6, TOP));
  // Dine-in 2P round tables: (7,2) and (12,2)
  for (const tx of [7, 12]) {
    addMesh(sc, tables.parts.table_round_2, ...pt(tx, 2, 0.0));
    addMesh(sc, tables.parts.chair_2, ...pt(tx - 1, 2, 0.0), 90);
    addMesh(sc, tables.parts.chair_2, ...pt(tx + 1, 2, 0.0), -90);
  }
  addMesh(sc, foods.parts.dish_rice_ball, ...pt(7, 2, TABLE_TOP));
  addMesh(sc, foods.parts.dish_sandwich, ...pt(12, 2, TABLE_TOP));
  addMesh(sc, foods.parts.dish_egg_crepe, ...pt(9, 4, TOP + 0.01));
  // Chefs & guests (one rushing out through south arcade exit!)
  const ch1 = makeMiniChef('#fbf6ee', '#3b6a9a'); ch1.position.set(...pt(13, 5, 0)); sc.add(ch1);
  const ch2 = makeMiniChef('#fbf6ee', '#c95c48'); ch2.position.set(...pt(6, 4, 0)); sc.add(ch2);
  const ch3 = makeMiniChef('#fbf6ee', '#d9a441'); ch3.position.set(...pt(2.0, 5.1, 0)); sc.add(ch3); // running into arcade exit!
  const g1 = makeMiniGuest('#b85b48', '#422c22'); g1.position.set(...pt(6, 2, 0.05)); sc.add(g1);
  const g2 = makeMiniGuest('#528a94', '#382820'); g2.position.set(...pt(13, 2, 0.05)); sc.add(g2);
}

// ── 2) Render 1-5 (1F & 2F) EMPTY and POPULATED at 844x390 and 667x325 ──
const zones15 = [
  ['1-5_1F', 'shop_1-5_a', 16.5, 8.6, 0, -3.45 * TILE, populate15A],
  ['1-5_2F', 'shop_1-5_b', 16.5, 8.6, 0, 3.55 * TILE, populate15B],
];
for (const [label, prefix, cols, rows, cx, cz, popFn] of zones15) {
  for (const mode of ['empty', 'pop']) {
    const sc = makeScene('#e9decb');
    mountShopPrefix(sc, shop15New, prefix);
    if (mode === 'pop') popFn(sc);
    for (const [w, h] of [[844, 390], [667, 325]]) {
      const cam = frameShopCamera(w, h, cols, rows, cx, cz, 1.15);
      await renderShot(sc, cam, w, h, label + '_' + mode + '_' + w + 'x' + h + '.png');
    }
  }
}

// ── 3) Render 2-3 EMPTY and POPULATED at 844x390 and 667x325 ──
for (const mode of ['empty', 'pop']) {
  const sc = makeScene('#e9decb');
  mountShopPrefix(sc, shop23New, 'shop_2-3');
  if (mode === 'pop') populate23(sc);
  for (const [w, h] of [[844, 390], [667, 325]]) {
    const cam = frameShopCamera(w, h, 17.5, 8.8, -0.75, 0.0, 1.15);
    await renderShot(sc, cam, w, h, '2-3_' + mode + '_' + w + 'x' + h + '.png');
  }
}

// ── 4) Render LIVE shipped 1-5-lite.glb (1F + 2F) and 2-1-lite.glb for honest side-by-side comparison! ──
for (const [label, shopObj, prefix, cols, rows, cx, cz] of [
  ['live_1-5_a', shop15Live, 'shop_1-5_a', 12.6, 8.5, 0, -3.5 * TILE],
  ['live_1-5_b', shop15Live, 'shop_1-5_b', 12.6, 8.5, 0, 3.5 * TILE],
  ['live_2-1', shop21Live, 'shop_2-1', 10.6, 7.6, 0, 0],
]) {
  const sc = makeScene('#e9decb');
  mountShopPrefix(sc, shopObj, prefix);
  for (const [w, h] of [[844, 390], [667, 325]]) {
    const cam = frameShopCamera(w, h, cols, rows, cx, cz, 1.14);
    await renderShot(sc, cam, w, h, label + '_' + w + 'x' + h + '.png');
  }
}

window.__DONE = true;
</script>
</body>
</html>`;

const server = http.createServer((req, res) => {
  const url = (req.url || '/').split('?')[0];
  if (url === '/favicon.ico') { res.writeHead(204); res.end(); return; }
  if (url === '/' || url === '/index.html') {
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    res.end(HTML);
    return;
  }
  if (url.startsWith('/save/')) {
    const fname = path.basename(decodeURIComponent(url.slice(6)));
    const chunks = [];
    req.on('data', (c) => chunks.push(c));
    req.on('end', () => {
      const s = Buffer.concat(chunks).toString('utf8');
      const b64 = s.replace(/^data:image\/png;base64,/, '');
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
  args: [
    '--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl',
    '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox',
  ],
});
const page = await browser.newPage({ viewport: { width: 900, height: 600 } });
page.on('console', (m) => { if (m.type() === 'error' || m.text().startsWith('Loaded shop')) console.log('[browser]', m.text()); });
page.on('pageerror', (e) => console.error('[pageerror]', e.message));
await page.goto(`http://127.0.0.1:${port}/`, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => window.__DONE === true, null, { timeout: 180000 });
await browser.close();
server.close();
console.log('Rendered pilot shots to', OUT_RAW, 'count=', fs.readdirSync(OUT_RAW).length);
