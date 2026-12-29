// Headless WebGL Three.js renderer for Pilot v3 ("老店新開" — luminance 165..180, >225 <= 10%):
//   - Per-zone palette decoding (1-5_a muted sage-mint 1F vs 1-5_b warm milk-tea/wood 2F 包廂!)
//   - Canonical new 1-5.json (10 tables / 26 seats!)
//   - 2-3 zero-beam arcade, 1.25x scaled scooters, front-facing soy-milk cup, continuous opposite shops!
//   - All required closeups (UP/DOWN wood stairs, VV arrows, 1.3x mural + hood, scooters, soy cup, awnings!)
//   - Side-by-side live shipped 2-1-lite.glb and 4-2-lite.glb!
//
// Run: node art/redesign/render_pilot_v3.mjs [roundLabel]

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

const ROUND = process.argv[2] || 'v3_r1';
const OUT_RAW = path.join('/tmp/pilot-v3-renders', ROUND);
fs.mkdirSync(OUT_RAW, { recursive: true });

// Optional lighting overrides via env vars for fast tuning iterations
const EXPOSURE = Number(process.env.V3_EXPOSURE || '0.86');
const HEMI = Number(process.env.V3_HEMI || '0.68');
const SUN = Number(process.env.V3_SUN || '1.36');
const ENV_I = Number(process.env.V3_ENV || '0.46');
const DARK_R = Number(process.env.V3_DARK_R || '0.56');
const DARK_G = Number(process.env.V3_DARK_G || '0.43');
const DARK_B = Number(process.env.V3_DARK_B || '0.38');
const BG_15A = process.env.V3_BG_15A || '#b5a892';
const BG_15B = process.env.V3_BG_15B || '#8db2ca';
const BG_23 = process.env.V3_BG_23 || '#96b4c6';
const BG_LIVE = process.env.V3_BG_LIVE || '#b5a892';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.glb': 'model/gltf-binary',
  '.wasm': 'application/wasm',
};

const CFG = { EXPOSURE, HEMI, SUN, ENV_I, DARK: [DARK_R, DARK_G, DARK_B], BG_15A, BG_15B, BG_23, BG_LIVE };

const HTML = `<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>html,body,canvas{margin:0;padding:0;overflow:hidden;background:#8ea8b8;}</style>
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

const CFG = ${JSON.stringify(CFG)};
const DARK = CFG.DARK;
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
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\\nroughnessFactor = mix(roughnessFactor, 0.22, vGloss);');
  };
  return m;
}

// Clearer windows so outside street/rooftops read sharply!
const glassMat = new THREE.MeshStandardMaterial({
  vertexColors: true, roughness: 0.14, transparent: true, opacity: 0.20, depthWrite: false, side: THREE.DoubleSide,
});
const shadeMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, side: THREE.DoubleSide,
  vertexShader: 'attribute vec3 color; varying float a; void main() { a = 1. - color.r; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: 'varying float a; void main() { gl_FragColor = vec4(.28, .18, .13, a * a * .38); }',
});

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = CFG.EXPOSURE;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
document.body.appendChild(renderer.domElement);

const pmrem = new THREE.PMREMGenerator(renderer);
const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
const glazeMat = makeGlazedMat();

const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);

function makeTable(book, venueId, shopId, extraPal = null) {
  const pal = {
    ...(book.palette || {}),
    ...(venueId && book.venues?.[venueId] ? book.venues[venueId] : {}),
    ...(shopId && book.shops?.[shopId]?.palette ? book.shops[shopId].palette : {}),
    ...(extraPal || {}),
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
  const baseTable = makeTable(book, shop.venue, shopId);
  const zoneTables = {};
  if (Array.isArray(shop.zones)) {
    for (const z of shop.zones) {
      if (z.node && z.palette) {
        zoneTables[z.node] = makeTable(book, shop.venue, shopId, z.palette);
      }
    }
  }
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
    let table = baseTable;
    for (const [zNode, zTab] of Object.entries(zoneTables)) {
      if (name === zNode || name.startsWith(zNode + '_')) { table = zTab; break; }
    }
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
  console.log('Loaded shop', urlBase, Object.keys(nodes), 'zoneTables=', Object.keys(zoneTables));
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

function makeMiniChef(accent = '#c4563a') {
  const grp = new THREE.Group();
  const mk = (geo, hex, rough = 0.58) => { const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: hex, roughness: rough })); m.castShadow = true; m.receiveShadow = true; return m; };
  const body = mk(new THREE.CapsuleGeometry(0.145, 0.14, 8, 16), '#dfd9ce'); body.position.y = 0.23; grp.add(body);
  const apron = mk(new THREE.BoxGeometry(0.22, 0.20, 0.16), accent); apron.position.set(0, 0.20, 0.08); grp.add(apron);
  const head = mk(new THREE.SphereGeometry(0.17, 20, 14), '#dfbe9f', 0.48); head.position.y = 0.50; grp.add(head);
  for (const sx of [-1, 1]) {
    const eye = mk(new THREE.SphereGeometry(0.022, 10, 8), '#261c18', 0.28); eye.position.set(sx * 0.06, 0.49, 0.155); grp.add(eye);
    const cheek = mk(new THREE.SphereGeometry(0.028, 10, 8), '#cc8374', 0.65); cheek.scale.set(1.2, 0.7, 0.4); cheek.position.set(sx * 0.105, 0.46, 0.14); grp.add(cheek);
  }
  const hatBand = mk(new THREE.CylinderGeometry(0.155, 0.15, 0.08, 18), '#dcd6ca'); hatBand.position.y = 0.63; grp.add(hatBand);
  const hatTop = mk(new THREE.SphereGeometry(0.175, 18, 12), '#e0dad0'); hatTop.scale.set(1.0, 0.75, 1.0); hatTop.position.y = 0.71; grp.add(hatTop);
  return grp;
}

function makeMiniGuest(coat = '#588296', hair = '#4a352a') {
  const grp = new THREE.Group();
  const mk = (geo, hex, rough = 0.58) => { const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: hex, roughness: rough })); m.castShadow = true; m.receiveShadow = true; return m; };
  const body = mk(new THREE.CapsuleGeometry(0.125, 0.12, 8, 14), coat); body.position.y = 0.21; grp.add(body);
  const head = mk(new THREE.SphereGeometry(0.145, 18, 12), '#dcba9d', 0.48); head.position.y = 0.45; grp.add(head);
  const cap = mk(new THREE.SphereGeometry(0.152, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.58), hair); cap.position.y = 0.47; grp.add(cap);
  for (const sx of [-1, 1]) {
    const eye = mk(new THREE.SphereGeometry(0.018, 8, 8), '#261c18', 0.28); eye.position.set(sx * 0.05, 0.44, 0.132); grp.add(eye);
  }
  return grp;
}

function makePot(hex = '#4f8f78') {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.34) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const burner = m(new THREE.CylinderGeometry(0.24, 0.26, 0.06, 20), '#3d4144', 0.52); burner.position.y = 0.03; g.add(burner);
  const pot = m(new THREE.CylinderGeometry(0.21, 0.19, 0.22, 24), hex, 0.28); pot.position.y = 0.17; g.add(pot);
  const broth = m(new THREE.CylinderGeometry(0.18, 0.18, 0.03, 20), '#cfa242', 0.22); broth.position.y = 0.27; g.add(broth);
  const rim = m(new THREE.TorusGeometry(0.21, 0.016, 8, 24), '#c4c9cb', 0.26); rim.rotation.x = Math.PI / 2; rim.position.y = 0.28; g.add(rim);
  return g;
}

function makeGriddle() {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.34) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const base = m(new THREE.BoxGeometry(0.66, 0.10, 0.56), '#b8c0c4', 0.32); base.position.y = 0.05; g.add(base);
  const plate = m(new THREE.BoxGeometry(0.58, 0.04, 0.46), '#2f353b', 0.28); plate.position.set(0, 0.11, -0.02); g.add(plate);
  const guard = m(new THREE.BoxGeometry(0.62, 0.08, 0.03), '#a6aeb2', 0.32); guard.position.set(0, 0.14, -0.25); g.add(guard);
  for (const kx of [-0.18, 0, 0.18]) {
    const knob = m(new THREE.CylinderGeometry(0.025, 0.028, 0.04, 12), '#bd4737', 0.32); knob.rotation.x = Math.PI / 2; knob.position.set(kx, 0.05, 0.29); g.add(knob);
  }
  return g;
}

function makeCrate(itemColor = '#cfa96c') {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.64) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const box = m(new THREE.BoxGeometry(0.58, 0.16, 0.52), '#b88a58'); box.position.y = 0.08; g.add(box);
  const inner = m(new THREE.BoxGeometry(0.50, 0.06, 0.44), '#8a613a'); inner.position.y = 0.14; g.add(inner);
  for (const [ox, oz] of [[-0.12, -0.08], [0.10, -0.06], [0.0, 0.09]]) {
    const food = m(new THREE.SphereGeometry(0.09, 12, 8), itemColor, 0.45); food.scale.set(1.1, 0.65, 1.0); food.position.set(ox, 0.17, oz); g.add(food);
  }
  return g;
}

function makeBoard() {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.58) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const b = m(new THREE.BoxGeometry(0.54, 0.045, 0.42), '#cba97e'); b.position.y = 0.0225; g.add(b);
  const blade = m(new THREE.BoxGeometry(0.22, 0.015, 0.06), '#b4bcc0', 0.24); blade.position.set(0.10, 0.055, -0.08); blade.rotation.y = 0.35; g.add(blade);
  return g;
}

function makeSink() {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.30) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const rim = m(new THREE.BoxGeometry(0.62, 0.05, 0.54), '#b6bec2'); rim.position.y = 0.025; g.add(rim);
  const water = m(new THREE.BoxGeometry(0.48, 0.03, 0.38), '#6faac0', 0.14); water.position.set(0, 0.042, 0.02); g.add(water);
  const tap = m(new THREE.CylinderGeometry(0.022, 0.026, 0.24, 12), '#bdc5c8', 0.22); tap.position.set(0, 0.15, -0.20); g.add(tap);
  return g;
}

function makeTrashBin() {
  const g = new THREE.Group();
  const m = (geo, c, r = 0.52) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r })); x.castShadow = true; x.receiveShadow = true; return x; };
  const body = m(new THREE.CylinderGeometry(0.21, 0.17, 0.52, 20), '#4a8c76', 0.48); body.position.y = 0.26; g.add(body);
  const lid = m(new THREE.CylinderGeometry(0.23, 0.22, 0.06, 20), '#336b58', 0.44); lid.position.y = 0.54; g.add(lid);
  return g;
}

function makeScene(bgHex, warmTone = false) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(bgHex);
  scene.environment = envTex;
  scene.environmentIntensity = CFG.ENV_I;
  const sky = new THREE.HemisphereLight(warmTone ? '#ffebd1' : '#f7ead6', '#9e7c5f', CFG.HEMI);
  scene.add(sky);
  const sun = new THREE.DirectionalLight(warmTone ? '#ffdfb8' : '#f9e3c4', CFG.SUN);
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

function addMesh(scene, geo, x = 0, y = 0, z = 0, yawDeg = 0, scale = 1.0) {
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

// ── CANONICAL NEW 1-5 1F (LOWER half: rows 7..14 — 4 tables / 6 seats!) ──
// r07: #VV########XXXX#
// r08: T..WBD.=,,,,,,,#
// r09: C......,,h,th,,U
// r10: 5..CS..=,t,,h,H#
// r11: S......=,h,,t,H#
// r12: 4..SC..,,,,,h,H#
// r13: S......=th,,,,H#
// r14: #1C2S3####L##E##
function populate15A(sc) {
  const W = 16, H = 15;
  const pt = (cx, cz, y = 0) => { const [x, z] = cellToWorld(cx, cz, W, H); return [x, y, z]; };
  // Sink W(3,8), bowl rack B(4,8), dirty bowls D(5,8)
  const sk = makeSink(); sk.position.set(...pt(3, 8, TOP)); sc.add(sk);
  addMesh(sc, sliceTop(equip.parts.eq_bowl_rack, TOP - 0.01), ...pt(4, 8, 0.0));
  addMesh(sc, wares.parts.ware_soup_bowl_dirty_stack_3, ...pt(5, 8, TOP));
  // Trash bin T(0,8)
  const bin = makeTrashBin(); bin.position.set(...pt(0, 8, 0)); sc.add(bin);
  // Left kitchen run C(0,9), 5(0,10) braised-pork, S(0,11), 4(0,12) rice, S(0,13)
  const bL = makeBoard(); bL.position.set(...pt(0, 9, TOP)); sc.add(bL);
  const c5 = makeCrate('#a85d3c'); c5.position.set(...pt(0, 10, TOP)); sc.add(c5);
  const p1 = makePot('#4d947a'); p1.position.set(...pt(0, 11, TOP)); sc.add(p1);
  const c4 = makeCrate('#dcd5c8'); c4.position.set(...pt(0, 12, TOP)); sc.add(c4);
  const p2 = makePot('#c85a3e'); p2.position.set(...pt(0, 13, TOP)); sc.add(p2);
  // Front counter run 1(1,14)C(2,14)2(3,14)S(4,14)3(5,14), L(10,14)
  for (const [cx, col] of [[1, '#d9cfc0'], [3, '#639e5c'], [5, '#cfb26b']]) {
    const c = makeCrate(col); c.position.set(...pt(cx, 14, TOP)); sc.add(c);
  }
  const bF = makeBoard(); bF.position.set(...pt(2, 14, TOP)); sc.add(bF);
  const pF = makePot('#4d947a'); pF.position.set(...pt(4, 14, TOP)); sc.add(pF);
  addMesh(sc, sliceTop(equip.parts.eq_winter_melon_machine, TOP - 0.01), ...pt(10, 14, 0.0), 180);
  // Islands CS(3..4,10) & SC(3..4,12)
  for (const [cx, cz, kind] of [[3, 10, 'board'], [4, 10, 'pot'], [3, 12, 'pot'], [4, 12, 'board']]) {
    const o = kind === 'pot' ? makePot('#4d947a') : makeBoard();
    o.position.set(...pt(cx, cz, TOP)); sc.add(o);
  }
  // Pass counter foods: =(7,8), =(7,10), =(7,11), =(7,13)
  addMesh(sc, foods.parts.dish_wonton_soup, ...pt(7, 8, TOP));
  addMesh(sc, foods.parts.dish_braised_pork_rice, ...pt(7, 10, TOP));
  addMesh(sc, foods.parts.dish_dry_noodles, ...pt(7, 11, TOP));
  addMesh(sc, wares.parts.ware_soup_bowl_stack_4, ...pt(7, 13, TOP));
  // Restock U(15,9) & Host queue H(14,10..13)
  addMesh(sc, equip.parts.eq_storage_rack, ...pt(15, 9, 0.06));
  addMesh(sc, equip.parts.eq_restock_box_drink, ...pt(15, 9, 0.92));
  for (const cz of [10, 11, 12, 13]) addMesh(sc, equip.parts.eq_host_mat, ...pt(14, cz, 0.0));
  addMesh(sc, equip.parts.eq_host_sign, ...pt(14.5, 13.0, 0.0), -18);
  // NEW 1F tables (4 tables / 6 seats!):
  // solo1(11,9) + chair(12,9)
  addMesh(sc, tables.parts.table_solo, ...pt(11, 9, 0.0));
  addMesh(sc, tables.parts.chair_solo, ...pt(12, 9, 0.0), -90);
  addMesh(sc, foods.parts.dish_wonton_soup, ...pt(11, 9, TABLE_TOP));
  // round2(9,10) + chairs(9,9),(9,11)
  addMesh(sc, tables.parts.table_round_2, ...pt(9, 10, 0.0));
  addMesh(sc, tables.parts.chair_2, ...pt(9, 9, 0.0), 0);
  addMesh(sc, tables.parts.chair_2, ...pt(9, 11, 0.0), 180);
  addMesh(sc, foods.parts.dish_braised_pork_rice, ...pt(9, 10, TABLE_TOP));
  // round2(12,11) + chairs(12,10),(12,12)
  addMesh(sc, tables.parts.table_round_2, ...pt(12, 11, 0.0));
  addMesh(sc, tables.parts.chair_2, ...pt(12, 10, 0.0), 0);
  addMesh(sc, tables.parts.chair_2, ...pt(12, 12, 0.0), 180);
  addMesh(sc, foods.parts.dish_dry_noodles, ...pt(12, 11, TABLE_TOP));
  // solo1(8,13) + chair(9,13)
  addMesh(sc, tables.parts.table_solo, ...pt(8, 13, 0.0));
  addMesh(sc, tables.parts.chair_solo, ...pt(9, 13, 0.0), -90);
  addMesh(sc, foods.parts.dish_winter_melon_tea, ...pt(8, 13, TABLE_TOP));
  // Chefs & guests (spawns [5,11], [11,10])
  const ch1 = makeMiniChef('#c4563a'); ch1.position.set(...pt(5, 11, 0)); sc.add(ch1);
  const ch2 = makeMiniChef('#4f8f78'); ch2.position.set(...pt(11, 10, 0)); sc.add(ch2);
  const ch3 = makeMiniChef('#cc9830'); ch3.position.set(...pt(12.8, 8.2, 0)); sc.add(ch3);
  const g1 = makeMiniGuest('#c4563a', '#4a352a'); g1.position.set(...pt(14, 11, 0)); sc.add(g1);
  const g2 = makeMiniGuest('#588296', '#382820'); g2.position.set(...pt(14, 12, 0)); sc.add(g2);
  const g3 = makeMiniGuest('#6e9b64', '#4d3629'); g3.position.set(...pt(12, 10, 0.05)); sc.add(g3);
}

// ── CANONICAL NEW 1-5 2F 包廂 (UPPER half: rows 0..7 — 6 tables / 20 seats!) ──
// r00: ____#=###=######
// r01: ##U#U,hth,hth,,U
// r02: #,,,,,,,,,,,,,,#
// r03: C,hhh,hh,hh,h,,#
// r04: R,ttt,tt,tt,t,,#
// r05: C,hhh,hh,hh,h,,L
// r06: R,,,,,,,,,,,,,,#
// r07: #VV########XXXX#
function populate15B(sc) {
  const W = 16, H = 15;
  const pt = (cx, cz, y = 0) => { const [x, z] = cellToWorld(cx, cz, W, H); return [x, y, z]; };
  // Cold coolers R(0,4) tofu, R(0,6) cucumber
  addMesh(sc, equip.parts.eq_cooler_tofu, ...pt(0, 4, 0.0), 90);
  addMesh(sc, equip.parts.eq_cooler_cucumber, ...pt(0, 6, 0.0), 90);
  // Cold prep counters C(0,3), C(0,5) + drink L(15,5)
  addMesh(sc, foods.parts.dish_century_egg_tofu, ...pt(0, 3, TOP));
  addMesh(sc, foods.parts.dish_cold_cucumber, ...pt(0, 5, TOP));
  addMesh(sc, sliceTop(equip.parts.eq_winter_melon_machine, TOP - 0.01), ...pt(15, 5, 0.0), -90);
  // Warehouse racks U(2,1), U(4,1), U(15,1)
  for (const [ux, box] of [
    [2, equip.parts.eq_restock_box_cucumber],
    [4, equip.parts.eq_restock_box_tofu],
    [15, equip.parts.eq_restock_box_drink],
  ]) {
    addMesh(sc, equip.parts.eq_storage_rack, ...pt(ux, 1, 0.06));
    addMesh(sc, box, ...pt(ux, 1, 0.92));
  }
  // NEW 2F tables (6 tables / 20 seats!):
  // 1) long6 [2,4] size [3,1] -> center (3, 4)
  addMesh(sc, tables.parts.table_long_6, ...pt(3, 4, 0.0));
  for (const cx of [2, 3, 4]) { addMesh(sc, tables.parts.chair_6, ...pt(cx, 3, 0.0), 0); addMesh(sc, tables.parts.chair_6, ...pt(cx, 5, 0.0), 180); }
  addMesh(sc, foods.parts.dish_wonton_soup, ...pt(2.3, 4, TABLE_TOP));
  addMesh(sc, foods.parts.dish_braised_pork_rice, ...pt(3.0, 4, TABLE_TOP));
  addMesh(sc, foods.parts.dish_cold_cucumber, ...pt(3.7, 4, TABLE_TOP));
  // 2) long4 [6,4] size [2,1] -> center (6.5, 4)
  addMesh(sc, tables.parts.table_long_4, ...pt(6.5, 4, 0.0));
  for (const cx of [6, 7]) { addMesh(sc, tables.parts.chair_4, ...pt(cx, 3, 0.0), 0); addMesh(sc, tables.parts.chair_4, ...pt(cx, 5, 0.0), 180); }
  addMesh(sc, foods.parts.dish_dry_noodles, ...pt(6.2, 4, TABLE_TOP));
  addMesh(sc, foods.parts.dish_winter_melon_tea, ...pt(6.8, 4, TABLE_TOP));
  // 3) long4 [9,4] size [2,1] -> center (9.5, 4)
  addMesh(sc, tables.parts.table_long_4, ...pt(9.5, 4, 0.0));
  for (const cx of [9, 10]) { addMesh(sc, tables.parts.chair_4, ...pt(cx, 3, 0.0), 0); addMesh(sc, tables.parts.chair_4, ...pt(cx, 5, 0.0), 180); }
  addMesh(sc, foods.parts.dish_century_egg_tofu, ...pt(9.2, 4, TABLE_TOP));
  addMesh(sc, foods.parts.dish_wonton_soup, ...pt(9.8, 4, TABLE_TOP));
  // 4) round2 [7,1] + chairs(6,1),(8,1)
  addMesh(sc, tables.parts.table_round_2, ...pt(7, 1, 0.0));
  addMesh(sc, tables.parts.chair_2, ...pt(6, 1, 0.0), 90);
  addMesh(sc, tables.parts.chair_2, ...pt(8, 1, 0.0), -90);
  addMesh(sc, foods.parts.dish_braised_pork_rice, ...pt(7, 1, TABLE_TOP));
  // 5) round2 [11,1] + chairs(10,1),(12,1)
  addMesh(sc, tables.parts.table_round_2, ...pt(11, 1, 0.0));
  addMesh(sc, tables.parts.chair_2, ...pt(10, 1, 0.0), 90);
  addMesh(sc, tables.parts.chair_2, ...pt(12, 1, 0.0), -90);
  addMesh(sc, foods.parts.dish_dry_noodles, ...pt(11, 1, TABLE_TOP));
  // 6) round2 [12,4] + chairs(12,3),(12,5)
  addMesh(sc, tables.parts.table_round_2, ...pt(12, 4, 0.0));
  addMesh(sc, tables.parts.chair_2, ...pt(12, 3, 0.0), 0);
  addMesh(sc, tables.parts.chair_2, ...pt(12, 5, 0.0), 180);
  addMesh(sc, foods.parts.dish_century_egg_tofu, ...pt(12, 4, TABLE_TOP));
  // Staff & seated guests (spawns [1,5], [6,2])
  const ch1 = makeMiniChef('#c4563a'); ch1.position.set(...pt(1, 5, 0)); sc.add(ch1);
  const ch2 = makeMiniChef('#4f8f78'); ch2.position.set(...pt(6, 2, 0)); sc.add(ch2);
  const g1 = makeMiniGuest('#c4563a', '#3d2a20'); g1.position.set(...pt(2, 3, 0.06)); sc.add(g1);
  const g2 = makeMiniGuest('#4f8f78', '#4a352a'); g2.position.set(...pt(4, 5, 0.06)); sc.add(g2);
  const g3 = makeMiniGuest('#cc9830', '#32241d'); g3.position.set(...pt(6, 3, 0.06)); sc.add(g3);
  const g4 = makeMiniGuest('#588296', '#4a352a'); g4.position.set(...pt(10, 5, 0.06)); sc.add(g4);
  const g5 = makeMiniGuest('#a85d4d', '#3a2920'); g5.position.set(...pt(12, 3, 0.06)); sc.add(g5);
  const g6 = makeMiniGuest('#6e9b64', '#402c22'); g6.position.set(...pt(8, 1, 0.06)); sc.add(g6);
}

// ── 2-3 POPULATED (1.25x SCALED SCOOTERS in light-painted bays!) ──
function populate23(sc) {
  const W = 16, H = 8;
  const pt = (cx, cz, y = 0) => { const [x, z] = cellToWorld(cx, cz, W, H); return [x, y, z]; };
  // TWO 1.25x ENLARGED UNOBSTRUCTED SCOOTERS centered inside elongated light-painted bays (1.02..2.98 and 3.88..5.84)!
  addMesh(sc, equip.parts.eq_scooter_rider, ...pt(-0.24, 1.50, 0.0), 180, 1.25);
  addMesh(sc, equip.parts.eq_scooter_parked, ...pt(-0.24, 4.36, 0.0), 0, 1.25);
  // Central L-island
  addMesh(sc, sliceTop(equip.parts.eq_soy_milk_machine, TOP - 0.01), ...pt(8, 4, 0.0));
  addMesh(sc, foods.parts.dish_soy_milk, ...pt(9, 4, TOP));
  addMesh(sc, sliceTop(equip.parts.eq_black_tea_machine, TOP - 0.01), ...pt(10, 4, 0.0));
  addMesh(sc, wares.parts.ware_paper_bag_open, ...pt(11, 4, TOP));
  for (const cx of [10, 11]) { const gr = makeGriddle(); gr.position.set(...pt(cx, 5, TOP)); sc.add(gr); }
  // Right wall G(15,4), A(15,5), 4(15,6)
  const grR = makeGriddle(); grR.position.set(...pt(15, 4, TOP)); grR.rotation.y = -Math.PI / 2; sc.add(grR);
  addMesh(sc, sliceTop(equip.parts.eq_onigiri_station, TOP - 0.01), ...pt(15, 5, 0.0), -90);
  const cr4 = makeCrate('#c99a4a'); cr4.position.set(...pt(15, 6, TOP)); sc.add(cr4);
  // Front counter run 1(7), C(8), 2(9), G(10), 3(11), A(12), C(13) at z=7
  const cr1 = makeCrate('#d1c19f'); cr1.position.set(...pt(7, 7, TOP)); sc.add(cr1);
  const b1 = makeBoard(); b1.position.set(...pt(8, 7, TOP)); sc.add(b1);
  const cr2 = makeCrate('#63a35b'); cr2.position.set(...pt(9, 7, TOP)); sc.add(cr2);
  const grF = makeGriddle(); grF.position.set(...pt(10, 7, TOP)); sc.add(grF);
  const cr3 = makeCrate('#dcd7cc'); cr3.position.set(...pt(11, 7, TOP)); sc.add(cr3);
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
  const ch1 = makeMiniChef('#4c8ab0'); ch1.position.set(...pt(13, 5, 0)); sc.add(ch1);
  const ch2 = makeMiniChef('#bd4737'); ch2.position.set(...pt(6, 4, 0)); sc.add(ch2);
  const ch3 = makeMiniChef('#cf9c2e'); ch3.position.set(...pt(2.0, 5.2, 0)); sc.add(ch3);
  const g1 = makeMiniGuest('#bd4737', '#3d2a20'); g1.position.set(...pt(6, 2, 0.05)); sc.add(g1);
  const g2 = makeMiniGuest('#4c8ab0', '#33241d'); g2.position.set(...pt(13, 2, 0.05)); sc.add(g2);
}

// ── 1) 1-5 1F (rows 7..15, centerZ = +3.58*TILE to cleanly frame front wall at z=15.03!) & 2F (rows 0..7) ──
const zones15 = [
  ['1-5_1F', 'shop_1-5_a', 16.6, 9.2, 0, 3.55 * TILE, populate15A, CFG.BG_15A, true],
  ['1-5_2F', 'shop_1-5_b', 16.6, 8.9, 0, -3.55 * TILE, populate15B, CFG.BG_15B, true],
];
for (const [label, prefix, cols, rows, cx, cz, popFn, bg, warm] of zones15) {
  for (const mode of ['empty', 'pop']) {
    const sc = makeScene(bg, warm);
    mountShopPrefix(sc, shop15New, prefix);
    if (mode === 'pop') popFn(sc);
    for (const [w, h] of [[844, 390], [667, 325]]) {
      const cam = frameShopCamera(w, h, cols, rows, cx, cz, 1.14);
      await renderShot(sc, cam, w, h, label + '_' + mode + '_' + w + 'x' + h + '.png');
    }
  }
}

// ── 2) 2-3 empty & pop ──
for (const mode of ['empty', 'pop']) {
  const sc = makeScene(CFG.BG_23, false);
  mountShopPrefix(sc, shop23New, 'shop_2-3');
  if (mode === 'pop') populate23(sc);
  for (const [w, h] of [[844, 390], [667, 325]]) {
    const cam = frameShopCamera(w, h, 17.6, 8.9, -0.95, 0.0, 1.14);
    await renderShot(sc, cam, w, h, '2-3_' + mode + '_' + w + 'x' + h + '.png');
  }
}

// ── 3) Live shipped 2-1 & 4-2 for side-by-side comparison ──
for (const [label, shopObj, prefix, cols, rows] of [
  ['live_2-1', shop21Live, 'shop_2-1', 10.6, 7.6],
  ['live_4-2', shop42Live, 'shop_4-2', 13.4, 9.4],
]) {
  const sc = makeScene(CFG.BG_LIVE, true);
  mountShopPrefix(sc, shopObj, prefix);
  for (const [w, h] of [[844, 390], [667, 325]]) {
    const cam = frameShopCamera(w, h, cols, rows, 0, 0, 1.13);
    await renderShot(sc, cam, w, h, label + '_' + w + 'x' + h + '.png');
  }
}

// ── 4) Required Enlarged Closeups (720x540) ──
{
  const sc = makeScene(CFG.BG_15A, true);
  mountShopPrefix(sc, shop15New, 'shop_1-5_a');
  // 1F UP wood stairs + glowing 2F + ↑ plaque
  const cUp = new THREE.PerspectiveCamera(36, 4 / 3, 0.1, 40);
  cUp.position.set(3.2, 3.1, 4.4);
  cUp.lookAt(3.55, 0.78, -0.55);
  await renderShot(sc, cUp, 720, 540, 'zoom_1-5_1F_up_stairs.png');

  // 1F 1.3x noodle-bowl mural (unobstructed by lanterns!)
  const cMural = new THREE.PerspectiveCamera(36, 4 / 3, 0.1, 40);
  cMural.position.set(-1.05, 2.35, 3.6);
  cMural.lookAt(-1.05, 1.05, -0.45);
  await renderShot(sc, cMural, 720, 540, 'zoom_1-5_1F_mural.png');

  // 1F left-wall brushed-steel exhaust hood
  const cHood = new THREE.PerspectiveCamera(38, 4 / 3, 0.1, 40);
  cHood.position.set(-1.4, 2.75, 6.2);
  cHood.lookAt(-5.9, 1.15, 3.5);
  await renderShot(sc, cHood, 720, 540, 'zoom_1-5_1F_exhaust_hood.png');

  // 1F VV UP arrow
  const cVV1 = new THREE.PerspectiveCamera(32, 4 / 3, 0.1, 40);
  cVV1.position.set(-4.3, 2.2, 2.8);
  cVV1.lookAt(-4.5, 0.85, -0.35);
  await renderShot(sc, cVV1, 720, 540, 'zoom_1-5_1F_dumbwaiter_up.png');
}
{
  const sc = makeScene(CFG.BG_15B, true);
  mountShopPrefix(sc, shop15New, 'shop_1-5_b');
  // 2F DOWN enclosed indoor stairwell (check 1F floor visible & ZERO sky!)
  const cDn = new THREE.PerspectiveCamera(38, 4 / 3, 0.1, 40);
  cDn.position.set(3.6, 4.8, 3.1);
  cDn.lookAt(3.75, -0.60, 0.05);
  await renderShot(sc, cDn, 720, 540, 'zoom_1-5_2F_down_stairs.png');

  // 2F VV DOWN arrow
  const cVV2 = new THREE.PerspectiveCamera(32, 4 / 3, 0.1, 40);
  cVV2.position.set(-4.3, 2.2, 2.8);
  cVV2.lookAt(-4.5, 0.65, -0.35);
  await renderShot(sc, cVV2, 720, 540, 'zoom_1-5_2F_dumbwaiter_down.png');
}
{
  const sc = makeScene(CFG.BG_23, false);
  mountShopPrefix(sc, shop23New, 'shop_2-3');
  populate23(sc);
  // 1.25x scooters + light bays + zero beam + zero front pillar!
  const cBikes = new THREE.PerspectiveCamera(38, 4 / 3, 0.1, 40);
  cBikes.position.set(-9.2, 4.3, 4.8);
  cBikes.lookAt(-5.4, 0.55, -0.4);
  await renderShot(sc, cBikes, 720, 540, 'zoom_2-3_scooters_bay.png');

  // Giant front-facing 3D soy-milk cup drink hero!
  // pillar is at (1.18, 0.28) in 16x8 map -> world x=(1.18-8)*0.75=-5.115, z=(0.28-4)*0.75=-2.79, y=1.72..2.75
  const cCup = new THREE.PerspectiveCamera(34, 4 / 3, 0.1, 40);
  cCup.position.set(-5.0, 2.55, 0.15);
  cCup.lookAt(-5.12, 2.15, -2.79);
  await renderShot(sc, cCup, 720, 540, 'zoom_2-3_soy_milk_cup.png');

  // Exit awnings vs central scooter lightbox clearance + opposite shop row!
  const cAw = new THREE.PerspectiveCamera(38, 4 / 3, 0.1, 40);
  cAw.position.set(-7.9, 2.25, 2.6);
  cAw.lookAt(-3.75, 1.05, 0.0);
  await renderShot(sc, cAw, 720, 540, 'zoom_2-3_awning_lightbox.png');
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
console.log('Rendered pilot v3 shots to', OUT_RAW, 'count=', fs.readdirSync(OUT_RAW).length, 'CFG=', JSON.stringify(CFG));
