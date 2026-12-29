// Data-driven headless WebGL Three.js renderer for ALL 12 redesigned shops (17 views):
//   - Parses exact canonical art/redesign/maps/<id>.json grids, tables[], stock[], spawns[]
//   - Separate calibrated daytime lighting (165..180, >225 <= 10%) vs 1-6 night lighting (140..165, >225 <= 10%)
//   - Renders empty & populated at 844x390 and 667x325 + 1-5/2-3 polish closeups!
//
// Run: node art/redesign/render_all_12.mjs [roundLabel]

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

const ROUND = process.argv[2] || 'all12_r1';
const USE_LITE = process.env.GLB_MODE === 'lite';
const ONLY_SHOPS = process.env.ONLY_SHOPS ? process.env.ONLY_SHOPS.split(',') : null;
const ONLY_POP = !!process.env.ONLY_POP;
const ONLY_667 = !!process.env.ONLY_667;
const SKIP_ZOOMS = !!process.env.SKIP_ZOOMS;
const OUT_RAW = path.join('/tmp/all12-renders', ROUND);
fs.mkdirSync(OUT_RAW, { recursive: true });

const CFG = {
  DAY: {
    EXPOSURE: Number(process.env.DAY_EXP || '1.18'),
    HEMI: Number(process.env.DAY_HEMI || '0.90'),
    SUN: Number(process.env.DAY_SUN || '1.74'),
    ENV: Number(process.env.DAY_ENV || '0.60'),
    DARK: [0.62, 0.50, 0.44],
  },
  NIGHT: {
    EXPOSURE: Number(process.env.NGT_EXP || '1.60'),
    HEMI: Number(process.env.NGT_HEMI || '1.10'),
    SUN: Number(process.env.NGT_SUN || '2.05'),
    ENV: Number(process.env.NGT_ENV || '0.70'),
    DARK: [0.64, 0.52, 0.46],
  },
};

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
<style>html,body,canvas{margin:0;padding:0;overflow:hidden;background:#8aa0b0;}</style>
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

const USE_LITE = ${JSON.stringify(USE_LITE)};
const ONLY_SHOPS = ${JSON.stringify(ONLY_SHOPS)};
const ONLY_POP = ${JSON.stringify(ONLY_POP)};
const ONLY_667 = ${JSON.stringify(ONLY_667)};
const SKIP_ZOOMS = ${JSON.stringify(SKIP_ZOOMS)};
const CFG = ${JSON.stringify(CFG)};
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

function decodeGeometry(srcGeo, table, dark, isShade = false, isGlass = false) {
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
        : (e.a[k] + (e.b[k] - e.a[k]) * mix) * (dark[k] + (1 - dark[k]) * ao);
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
    parts[node.userData.name || node.name] = decodeGeometry(mesh.geometry, table, CFG.DAY.DARK);
  });
  return { parts };
}

async function loadShopGLB(shopId, isNight = false) {
  const urlBase = 'redesign/shops/' + shopId;
  const dark = isNight ? CFG.NIGHT.DARK : CFG.DAY.DARK;
  const [gltf, book, mapData] = await Promise.all([
    loader.loadAsync('/glb/' + urlBase + (USE_LITE ? '-lite' : '') + '.glb'),
    fetch('/glb/' + urlBase + '.json').then((r) => r.json()),
    fetch('/maps/' + shopId + '.json').then((r) => r.json()),
  ]);
  const shop = book.shops[shopId];
  const baseTable = makeTable(book, shop.venue, shopId);
  const zoneTables = {};
  if (Array.isArray(shop.zones)) {
    for (const z of shop.zones) {
      if (z.node && z.palette) zoneTables[z.node] = makeTable(book, shop.venue, shopId, z.palette);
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
    const geo = decodeGeometry(obj.geometry, table, dark, isShade, isGlass);
    const mat = isShade ? shadeMat : isGlass ? glassMat : glazeMat;
    const m = new THREE.Mesh(geo, mat);
    m.name = name;
    obj.matrixWorld.decompose(m.position, m.quaternion, m.scale);
    m.castShadow = !isShade && !isGlass;
    m.receiveShadow = !isShade && !isGlass;
    nodes[name] = m;
  });
  return { nodes, mapData };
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

const mkStd = (geo, c, r = 0.5) => {
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: c, roughness: r }));
  m.castShadow = true; m.receiveShadow = true;
  return m;
};
function makeMiniChef(accent = '#c4563a') {
  const g = new THREE.Group();
  const body = mkStd(new THREE.CapsuleGeometry(0.145, 0.14, 8, 16), '#dfd9ce'); body.position.y = 0.23; g.add(body);
  const apron = mkStd(new THREE.BoxGeometry(0.22, 0.20, 0.16), accent); apron.position.set(0, 0.20, 0.08); g.add(apron);
  const head = mkStd(new THREE.SphereGeometry(0.17, 16, 12), '#dfbe9f', 0.48); head.position.y = 0.50; g.add(head);
  for (const sx of [-1, 1]) {
    const eye = mkStd(new THREE.SphereGeometry(0.022, 8, 8), '#261c18', 0.28); eye.position.set(sx * 0.06, 0.49, 0.155); g.add(eye);
  }
  const hat = mkStd(new THREE.SphereGeometry(0.17, 16, 10), '#e0dad0'); hat.scale.set(1, 0.72, 1); hat.position.y = 0.69; g.add(hat);
  return g;
}
function makeMiniGuest(coat = '#588296', hair = '#4a352a') {
  const g = new THREE.Group();
  const body = mkStd(new THREE.CapsuleGeometry(0.125, 0.12, 8, 12), coat); body.position.y = 0.21; g.add(body);
  const head = mkStd(new THREE.SphereGeometry(0.145, 14, 10), '#dcba9d', 0.48); head.position.y = 0.45; g.add(head);
  const cap = mkStd(new THREE.SphereGeometry(0.152, 14, 8, 0, Math.PI * 2, 0, Math.PI * 0.58), hair); cap.position.y = 0.47; g.add(cap);
  return g;
}
function makePot(hex = '#4f8f78') {
  const g = new THREE.Group();
  const burner = mkStd(new THREE.CylinderGeometry(0.24, 0.26, 0.06, 16), '#3d4144', 0.52); burner.position.y = 0.03; g.add(burner);
  const pot = mkStd(new THREE.CylinderGeometry(0.21, 0.19, 0.22, 18), hex, 0.28); pot.position.y = 0.17; g.add(pot);
  const broth = mkStd(new THREE.CylinderGeometry(0.18, 0.18, 0.03, 16), '#cfa242', 0.22); broth.position.y = 0.27; g.add(broth);
  return g;
}
function makeGriddle() {
  const g = new THREE.Group();
  const base = mkStd(new THREE.BoxGeometry(0.64, 0.10, 0.54), '#b8c0c4', 0.32); base.position.y = 0.05; g.add(base);
  const plate = mkStd(new THREE.BoxGeometry(0.56, 0.04, 0.44), '#2f353b', 0.28); plate.position.set(0, 0.11, -0.02); g.add(plate);
  for (const kx of [-0.17, 0, 0.17]) {
    const kn = mkStd(new THREE.CylinderGeometry(0.024, 0.026, 0.04, 10), '#bd4737', 0.32); kn.rotation.x = Math.PI / 2; kn.position.set(kx, 0.05, 0.28); g.add(kn);
  }
  return g;
}
const CRATE_COLORS = {
  wonton: '#d9cfc0', scallion: '#639e5c', noodle: '#cfb26b', rice: '#dcd5c8', 'braised-pork': '#a85d3c', beef: '#8c3d34',
  toast: '#d1c19f', lettuce: '#63a35b', 'pork-floss': '#c99a4a', 'crepe-skin': '#e0cf9c', egg: '#e2d8be', 'radish-cake': '#cbc6bc', bun: '#c89b6e', pork: '#b8766e',
};
function makeCrate(col = '#cfa96c') {
  const g = new THREE.Group();
  const box = mkStd(new THREE.BoxGeometry(0.56, 0.16, 0.50), '#b88a58', 0.64); box.position.y = 0.08; g.add(box);
  const inner = mkStd(new THREE.BoxGeometry(0.48, 0.06, 0.42), '#8a613a', 0.68); inner.position.y = 0.14; g.add(inner);
  for (const [ox, oz] of [[-0.12, -0.08], [0.10, -0.06], [0, 0.09]]) {
    const f = mkStd(new THREE.SphereGeometry(0.085, 10, 8), col, 0.45); f.scale.set(1.1, 0.65, 1.0); f.position.set(ox, 0.17, oz); g.add(f);
  }
  return g;
}
function makeBoard() {
  const g = new THREE.Group();
  const b = mkStd(new THREE.BoxGeometry(0.52, 0.045, 0.40), '#cba97e', 0.58); b.position.y = 0.0225; g.add(b);
  const bl = mkStd(new THREE.BoxGeometry(0.20, 0.015, 0.055), '#b4bcc0', 0.24); bl.position.set(0.08, 0.055, -0.06); bl.rotation.y = 0.35; g.add(bl);
  return g;
}
function makeSink() {
  const g = new THREE.Group();
  const rim = mkStd(new THREE.BoxGeometry(0.60, 0.05, 0.52), '#b6bec2', 0.3); rim.position.y = 0.025; g.add(rim);
  const water = mkStd(new THREE.BoxGeometry(0.46, 0.03, 0.36), '#6faac0', 0.14); water.position.set(0, 0.042, 0.02); g.add(water);
  const tap = mkStd(new THREE.CylinderGeometry(0.022, 0.026, 0.24, 10), '#bdc5c8', 0.22); tap.position.set(0, 0.15, -0.18); g.add(tap);
  return g;
}
function makeTrash() {
  const g = new THREE.Group();
  const body = mkStd(new THREE.CylinderGeometry(0.20, 0.16, 0.52, 16), '#4a8c76', 0.48); body.position.y = 0.26; g.add(body);
  const lid = mkStd(new THREE.CylinderGeometry(0.22, 0.21, 0.06, 16), '#336b58', 0.44); lid.position.y = 0.54; g.add(lid);
  return g;
}

function makeScene(bgHex, isNight = false) {
  const c = isNight ? CFG.NIGHT : CFG.DAY;
  renderer.toneMappingExposure = c.EXPOSURE;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(bgHex);
  scene.environment = envTex;
  scene.environmentIntensity = c.ENV;
  const sky = new THREE.HemisphereLight(isNight ? '#ffdcb0' : '#ffebd1', isNight ? '#705848' : '#9e7c5f', c.HEMI);
  scene.add(sky);
  const sun = new THREE.DirectionalLight(isNight ? '#ffd29e' : '#ffdfb8', c.SUN);
  sun.position.set(6.0, 19.5, 8.0);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.near = 1; sun.shadow.camera.far = 52;
  const sd = 22;
  sun.shadow.camera.left = -sd; sun.shadow.camera.right = sd; sun.shadow.camera.top = sd; sun.shadow.camera.bottom = -sd;
  sun.shadow.bias = -0.0008;
  scene.add(sun);
  return scene;
}

function addMesh(scene, geo, x = 0, y = 0, z = 0, yawDeg = 0, scale = 1.0) {
  if (!geo) return null;
  const m = new THREE.Mesh(geo, glazeMat);
  m.position.set(x, y, z);
  m.rotation.y = (yawDeg * Math.PI) / 180;
  m.scale.setScalar(scale);
  m.castShadow = true; m.receiveShadow = true;
  scene.add(m);
  return m;
}
function cellToWorld(cx, cz, mapW, mapH) {
  return [(cx + 0.5 - mapW / 2) * TILE, (cz + 0.5 - mapH / 2) * TILE];
}

const [tables, wares, equip, foods] = await Promise.all([
  loadSharedBundle('redesign/tables'),
  loadSharedBundle('redesign/wares'),
  loadSharedBundle('redesign/equipment'),
  loadSharedBundle('redesign/foods'),
]);

const SHOP_LIST = ['1-1','1-2','1-3','1-4','1-5','1-6','2-1','2-2','2-3','2-4','2-5','2-6'];
const loadedShops = {};
for (const id of SHOP_LIST) loadedShops[id] = await loadShopGLB(id, id === '1-6');

// Data-driven populator using canonical map JSON!
function populateFromMap(sc, shopId, mapData, rect, isBanquet = false) {
  const [rx, ry, rw, rh] = rect;
  const [W, H] = mapData.size;
  const grid = mapData.grid;
  const pt = (cx, cz, y = 0) => { const [x, z] = cellToWorld(cx, cz, W, H); return [x, y, z]; };
  const inRect = (cx, cz) => cx >= rx && cx < rx + rw && cz >= ry && cz < ry + rh;
  const isBreakfast = shopId.startsWith('2-');
  const dishPool = isBreakfast
    ? [foods.parts.dish_soy_milk, foods.parts.dish_rice_ball, foods.parts.dish_egg_crepe, foods.parts.dish_sandwich]
    : [foods.parts.dish_wonton_soup, foods.parts.dish_braised_pork_rice, foods.parts.dish_dry_noodles, foods.parts.dish_cold_cucumber];
  const coolerMap = {};
  for (const p of (mapData.stock?.pairs || [])) coolerMap[p.station[0] + ',' + p.station[1]] = p.item;
  let foodIdx = 0;
  let passIdx = 0;

  for (let cz = ry; cz < ry + rh; cz++) {
    const row = grid[cz] || '';
    for (let cx = rx; cx < rx + rw; cx++) {
      const ch = row[cx];
      if (!ch || ch === '.' || ch === ',' || ch === '#' || ch === '_' || ch === 'V' || ch === 'X' || ch === 'h' || ch === 't' || ch === 'E' || ch === 'P') continue;
      if (ch >= '1' && ch <= '9') {
        const ing = mapData.crates?.[ch];
        const cr = makeCrate(CRATE_COLORS[ing] || '#cfb26b'); cr.position.set(...pt(cx, cz, TOP)); sc.add(cr);
      } else if (ch === 'C') {
        const b = makeBoard(); b.position.set(...pt(cx, cz, TOP)); sc.add(b);
      } else if (ch === 'S') {
        const p = makePot(cx % 2 ? '#c4563a' : '#4d947a'); p.position.set(...pt(cx, cz, TOP)); sc.add(p);
      } else if (ch === 'G') {
        const gr = makeGriddle(); gr.position.set(...pt(cx, cz, TOP)); sc.add(gr);
      } else if (ch === 'A') {
        addMesh(sc, sliceTop(equip.parts.eq_onigiri_station, TOP - 0.01), ...pt(cx, cz, 0));
      } else if (ch === 'N') {
        addMesh(sc, sliceTop(equip.parts.eq_prep_counter || equip.parts.eq_onigiri_station, TOP - 0.01), ...pt(cx, cz, 0));
      } else if (ch === 'J') {
        addMesh(sc, equip.parts.eq_stall_rack, ...pt(cx, cz, 0));
      } else if (ch === 'W') {
        const sk = makeSink(); sk.position.set(...pt(cx, cz, TOP)); sc.add(sk);
      } else if (ch === 'B') {
        addMesh(sc, sliceTop(equip.parts.eq_bowl_rack, TOP - 0.01), ...pt(cx, cz, 0));
      } else if (ch === 'D') {
        addMesh(sc, wares.parts.ware_soup_bowl_dirty_stack_3, ...pt(cx, cz, TOP));
      } else if (ch === 'T') {
        const tr = makeTrash(); tr.position.set(...pt(cx, cz, 0)); sc.add(tr);
      } else if (ch === 'L') {
        const geo = isBreakfast ? equip.parts.eq_soy_milk_machine : equip.parts.eq_winter_melon_machine;
        const yaw = cz === H - 1 ? 180 : cx === 0 ? 90 : cx === W - 1 ? -90 : 0;
        addMesh(sc, sliceTop(geo, TOP - 0.01), ...pt(cx, cz, 0), yaw);
      } else if (ch === 'M') {
        addMesh(sc, sliceTop(equip.parts.eq_black_tea_machine, TOP - 0.01), ...pt(cx, cz, 0), cz === H - 1 ? 180 : 0);
      } else if (ch === 'R') {
        const it = coolerMap[cx + ',' + cz];
        const geo = it === 'century-egg-tofu' ? equip.parts.eq_cooler_tofu : equip.parts.eq_cooler_cucumber;
        addMesh(sc, geo, ...pt(cx, cz, 0), cx === 0 ? 90 : 0);
      } else if (ch === 'U') {
        addMesh(sc, equip.parts.eq_storage_rack, ...pt(cx, cz, 0.06));
        addMesh(sc, equip.parts.eq_restock_box_drink, ...pt(cx, cz, 0.92));
      } else if (ch === 'H') {
        addMesh(sc, equip.parts.eq_host_mat, ...pt(cx, cz, 0));
      } else if (ch === '=') {
        if (passIdx % 2 === 0) addMesh(sc, dishPool[passIdx % dishPool.length], ...pt(cx, cz, TOP));
        passIdx++;
      } else if (ch === 'k' && shopId === '2-3') {
        // Approved 1.25x scooters inside elongated light bays!
        if (cz === 2) addMesh(sc, equip.parts.eq_scooter_rider, ...pt(-0.24, 1.50, 0), 180, 1.25);
        else addMesh(sc, equip.parts.eq_scooter_parked, ...pt(-0.24, 4.36, 0), 0, 1.25);
      }
    }
  }
  // Host sign next to first H
  if (mapData.seating?.host?.length) {
    const [hx, hz] = mapData.seating.host[mapData.seating.host.length - 1];
    if (inRect(hx, hz)) addMesh(sc, equip.parts.eq_host_sign, ...pt(hx + 0.4, hz, 0), -18);
  }
  // Tables & chairs + sample foods + seated guests!
  const guestCols = ['#c4563a', '#4f8f78', '#cc9830', '#588296', '#a85d4d', '#6e9b64'];
  let tIdx = 0;
  for (const tb of (mapData.tables || [])) {
    const [tx, tz] = tb.at;
    const [tw, th] = tb.size || [1, 1];
    if (!inRect(tx, tz)) continue;
    const cx = tx + (tw - 1) / 2.0, cz = tz + (th - 1) / 2.0;
    let tGeo = tables.parts.table_round_2, cGeo = tables.parts.chair_2;
    if (tb.kind === 'solo') { tGeo = tables.parts.table_solo; cGeo = tables.parts.chair_solo; }
    else if (tb.kind === 'long' && tb.seats >= 6) {
      tGeo = (isBanquet && tables.parts.table_feast_6) ? tables.parts.table_feast_6 : tables.parts.table_long_6;
      cGeo = (isBanquet && tables.parts.chair_feast) ? tables.parts.chair_feast : tables.parts.chair_6;
    } else if (tb.kind === 'long') {
      tGeo = tables.parts.table_long_4;
      cGeo = (isBanquet && tables.parts.chair_feast) ? tables.parts.chair_feast : tables.parts.chair_4;
    }
    addMesh(sc, tGeo, ...pt(cx, cz, 0));
    // Drape festive red runner cloth on 4-seat banquet tables too so whole 2F banquet reads red-cloth!
    if (isBanquet && tb.kind === 'long' && tb.seats === 4) {
      const cloth = mkStd(new THREE.BoxGeometry(tw * TILE - 0.08, 0.03, th * TILE - 0.08), '#b53333', 0.62);
      cloth.position.set(...pt(cx, cz, TABLE_TOP - 0.01)); sc.add(cloth);
    }
    addMesh(sc, dishPool[foodIdx % dishPool.length], ...pt(cx, cz, TABLE_TOP)); foodIdx++;
    // Match adjacent 'h' chairs on grid!
    for (let dz = -1; dz <= th; dz++) {
      for (let dx = -1; dx <= tw; dx++) {
        if (dx >= 0 && dx < tw && dz >= 0 && dz < th) continue;
        const hx = tx + dx, hz = tz + dz;
        if (hx < rx || hx >= rx + rw || hz < ry || hz >= ry + rh) continue;
        if ((grid[hz] || '')[hx] === 'h') {
          let yaw = 0;
          if (dz < 0) yaw = 0; else if (dz >= th) yaw = 180; else if (dx < 0) yaw = 90; else yaw = -90;
          // Avoid overlapping corner diagonals
          if ((dx < 0 || dx >= tw) && (dz < 0 || dz >= th)) continue;
          addMesh(sc, cGeo, ...pt(hx, hz, 0), yaw);
          if ((tIdx + hx + hz) % 3 === 0) {
            const g = makeMiniGuest(guestCols[(hx + hz) % guestCols.length], '#3d2a20');
            g.position.set(...pt(hx, hz, 0.05)); sc.add(g);
          }
        }
      }
    }
    tIdx++;
  }
  // Chefs at spawns inside rect!
  const chefCols = ['#c4563a', '#4f8f78', '#cf9c2e', '#4c8ab0'];
  (mapData.spawns || []).forEach(([sx, sz], i) => {
    if (inRect(sx, sz)) {
      const ch = makeMiniChef(chefCols[i % chefCols.length]);
      ch.position.set(...pt(sx, sz, 0)); sc.add(ch);
    }
  });
}

function frameShopCamera(w, h, cols, rows, centerX = 0, centerZ = 0, pad = 1.14) {
  const aspect = w / h;
  const cam = new THREE.PerspectiveCamera(FOV, aspect, 0.2, 85);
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

function mountPrefix(scene, nodes, prefix) {
  for (const [name, mesh] of Object.entries(nodes)) {
    if (name === prefix || name.startsWith(prefix + '_')) scene.add(mesh.clone());
  }
}

// View specs covering ALL 12 shops (17 views)!
const VIEWS = [
  // Single-screen alley
  { key: '1-1', shop: '1-1', prefix: 'shop_1-1', rect: [0,0,10,6], cols: 11.2, rows: 7.2, cx: 0.1, cz: 0, bg: '#c6bcab' },
  { key: '1-2', shop: '1-2', prefix: 'shop_1-2', rect: [0,0,11,7], cols: 12.2, rows: 8.2, cx: 0, cz: 0, bg: '#c6bcab' },
  { key: '1-3', shop: '1-3', prefix: 'shop_1-3', rect: [0,0,13,8], cols: 14.2, rows: 9.0, cx: 0, cz: 0, bg: '#c0bba8' },
  // 1-4 dual horizontal (23x8, ONE continuous shop_1-4 model — cameras just pan!)
  { key: '1-4_K', shop: '1-4', prefix: 'shop_1-4', rect: [0,0,23,8], cols: 10.6, rows: 8.6, cx: -6.7 * TILE, cz: 0, bg: '#7d8182' },
  { key: '1-4_D', shop: '1-4', prefix: 'shop_1-4', rect: [0,0,23,8], cols: 17.4, rows: 8.6, cx: 3.4 * TILE, cz: 0, bg: '#7d8182' },
  // 1-5 dual vertical (16x15)
  { key: '1-5_1F', shop: '1-5', prefix: 'shop_1-5_a', rect: [0,7,16,8], cols: 16.6, rows: 9.2, cx: 0, cz: 3.55 * TILE, bg: '#b6ac9a' },
  { key: '1-5_2F', shop: '1-5', prefix: 'shop_1-5_b', rect: [0,0,16,8], cols: 16.6, rows: 8.9, cx: 0, cz: -3.55 * TILE, bg: '#98bcd2' },
  // 1-6 NIGHT dual vertical (16x15)
  { key: '1-6_1F', shop: '1-6', prefix: 'shop_1-6_a', rect: [0,7,16,8], cols: 16.6, rows: 9.2, cx: 0, cz: 3.55 * TILE, bg: '#68748a', night: true },
  { key: '1-6_2F', shop: '1-6', prefix: 'shop_1-6_b', rect: [0,0,16,8], cols: 16.6, rows: 8.9, cx: 0, cz: -3.55 * TILE, bg: '#5c6980', night: true, banquet: true },
  // Single-screen breakfast
  { key: '2-1', shop: '2-1', prefix: 'shop_2-1', rect: [0,0,13,6], cols: 14.0, rows: 7.2, cx: 0, cz: 0, bg: '#a8b8c6' },
  { key: '2-2', shop: '2-2', prefix: 'shop_2-2', rect: [0,0,13,8], cols: 14.2, rows: 9.0, cx: 0, cz: 0, bg: '#ccc2aa' },
  { key: '2-3', shop: '2-3', prefix: 'shop_2-3', rect: [0,0,16,8], cols: 17.6, rows: 8.9, cx: -0.95, cz: 0, bg: '#a2bfd0' },
  { key: '2-4', shop: '2-4', prefix: 'shop_2-4', rect: [0,0,16,8], cols: 17.2, rows: 9.0, cx: 0, cz: 0, bg: '#93aba3' },
  // 2-5 dual horizontal (17x8, ONE continuous shop_2-5 model — cameras just pan!)
  { key: '2-5_S', shop: '2-5', prefix: 'shop_2-5', rect: [0,0,17,8], cols: 11.8, rows: 8.6, cx: -3.1 * TILE, cz: 0, bg: '#8a867f' },
  { key: '2-5_G', shop: '2-5', prefix: 'shop_2-5', rect: [0,0,17,8], cols: 11.2, rows: 8.6, cx: 4.3 * TILE, cz: 0, bg: '#8a867f' },
  // 2-6 dual vertical (16x15)
  { key: '2-6_1F', shop: '2-6', prefix: 'shop_2-6_a', rect: [0,7,16,8], cols: 16.6, rows: 9.2, cx: 0, cz: 3.55 * TILE, bg: '#c4b8ac' },
  { key: '2-6_2F', shop: '2-6', prefix: 'shop_2-6_b', rect: [0,0,16,8], cols: 16.6, rows: 8.9, cx: 0, cz: -3.55 * TILE, bg: '#94b5ca' },
];

for (const v of VIEWS) {
  if (ONLY_SHOPS && !ONLY_SHOPS.includes(v.shop)) continue;
  const { nodes, mapData } = loadedShops[v.shop];
  for (const mode of (ONLY_POP ? ['pop'] : ['empty', 'pop'])) {
    const sc = makeScene(v.bg, !!v.night);
    mountPrefix(sc, nodes, v.prefix);
    if (mode === 'pop') populateFromMap(sc, v.shop, mapData, v.rect, !!v.banquet);
    for (const [w, h] of (ONLY_667 ? [[667, 325]] : [[844, 390], [667, 325]])) {
      const cam = frameShopCamera(w, h, v.cols, v.rows, v.cx, v.cz, 1.14);
      await renderShot(sc, cam, w, h, v.key + '_' + mode + '_' + w + 'x' + h + '.png');
    }
  }
}
if (!SKIP_ZOOMS) {

// Targeted hero closeups (1-5/2-3 frozen checks + ALL 7 revised heroes!)
{
  const sc = makeScene('#98bcd2', false);
  mountPrefix(sc, loadedShops['1-5'].nodes, 'shop_1-5_b');
  const c = new THREE.PerspectiveCamera(40, 4 / 3, 0.1, 40);
  c.position.set(0.0, 4.4, 2.2);
  c.lookAt(0.0, 0.5, -2.5);
  await renderShot(sc, c, 720, 540, 'zoom_1-5_2F_mural_screen_facade.png');
}
{
  const sc = makeScene('#a2bfd0', false);
  mountPrefix(sc, loadedShops['2-3'].nodes, 'shop_2-3');
  const c = new THREE.PerspectiveCamera(38, 4 / 3, 0.1, 40);
  c.position.set(0.6, 2.3, 1.8);
  c.lookAt(0.6, 1.05, -2.85);
  await renderShot(sc, c, 720, 540, 'zoom_2-3_back_wall_cup_gap.png');
}
{
  const sc = makeScene('#c6bcab', false);
  mountPrefix(sc, loadedShops['1-2'].nodes, 'shop_1-2');
  const c = new THREE.PerspectiveCamera(36, 4 / 3, 0.1, 40);
  c.position.set(0.04, 1.9, 1.5);
  c.lookAt(0.04, 1.22, -2.55);
  await renderShot(sc, c, 720, 540, 'zoom_1-2_noodles.png');
}
{
  const sc = makeScene('#a8b8c6', false);
  mountPrefix(sc, loadedShops['2-1'].nodes, 'shop_2-1');
  const c = new THREE.PerspectiveCamera(38, 4 / 3, 0.1, 40);
  c.position.set(0.0, 1.85, 2.1);
  c.lookAt(0.0, 1.12, -2.2);
  await renderShot(sc, c, 720, 540, 'zoom_2-1_shutter.png');
}
{
  const sc = makeScene('#ccc2aa', false);
  mountPrefix(sc, loadedShops['2-2'].nodes, 'shop_2-2');
  const c = new THREE.PerspectiveCamera(36, 4 / 3, 0.1, 40);
  c.position.set(1.12, 1.85, 0.9);
  c.lookAt(1.12, 1.20, -2.95);
  await renderShot(sc, c, 720, 540, 'zoom_2-2_onigiri.png');
}
{
  const sc = makeScene('#ccc2aa', false);
  mountPrefix(sc, loadedShops['2-2'].nodes, 'shop_2-2');
  const c = new THREE.PerspectiveCamera(38, 4 / 3, 0.1, 40);
  c.position.set(-2.6, 1.85, 0.5);
  c.lookAt(-4.46, 0.95, -2.59);
  await renderShot(sc, c, 720, 540, 'zoom_2-2_steamers.png');
}
{
  const sc = makeScene('#93aba3', false);
  mountPrefix(sc, loadedShops['2-4'].nodes, 'shop_2-4');
  const c = new THREE.PerspectiveCamera(38, 4 / 3, 0.1, 40);
  c.position.set(-2.0, 2.05, 2.35);
  c.lookAt(1.15, 0.85, -1.55);
  await renderShot(sc, c, 720, 540, 'zoom_2-4_partition.png');
}
{
  const sc = makeScene('#8a867f', false);
  mountPrefix(sc, loadedShops['2-5'].nodes, 'shop_2-5');
  populateFromMap(sc, '2-5', loadedShops['2-5'].mapData, [0,0,17,8], false);
  const c = new THREE.PerspectiveCamera(40, 4 / 3, 0.1, 40);
  c.position.set(1.4, 2.8, 4.1);
  c.lookAt(5.5, 0.9, -0.6);
  await renderShot(sc, c, 720, 540, 'zoom_2-5_gate_clock.png');
}
{
  const sc = makeScene('#c4b8ac', false);
  mountPrefix(sc, loadedShops['2-6'].nodes, 'shop_2-6_a');
  const c = new THREE.PerspectiveCamera(38, 4 / 3, 0.1, 40);
  c.position.set(-2.5, 2.2, 4.2);
  c.lookAt(-5.8, 0.95, 3.3);
  await renderShot(sc, c, 720, 540, 'zoom_2-6_1F_left_window.png');
}
{
  const sc = makeScene('#93aba3', false);
  mountPrefix(sc, loadedShops['2-4'].nodes, 'shop_2-4');
  populateFromMap(sc, '2-4', loadedShops['2-4'].mapData, [0,0,16,8], false);
  const c = new THREE.PerspectiveCamera(38, 4 / 3, 0.1, 40);
  c.position.set(-2.2, 2.4, 3.4);
  c.lookAt(0.8, 0.85, -1.5);
  await renderShot(sc, c, 720, 540, 'zoom_2-4_window_pop.png');
}
{
  const sc = makeScene('#94b5ca', false);
  mountPrefix(sc, loadedShops['2-6'].nodes, 'shop_2-6_b');
  populateFromMap(sc, '2-6', loadedShops['2-6'].mapData, [0,0,16,8], false);
  const c = new THREE.PerspectiveCamera(42, 4 / 3, 0.1, 40);
  c.position.set(0.6, 3.6, 3.4);
  c.lookAt(1.8, 0.65, -2.5);
  await renderShot(sc, c, 720, 540, 'zoom_2-6_2F_terrace.png');
}
{
  const sc = makeScene('#5c6980', true);
  mountPrefix(sc, loadedShops['1-6'].nodes, 'shop_1-6_b');
  populateFromMap(sc, '1-6', loadedShops['1-6'].mapData, [0,0,16,8], true);
  const c = new THREE.PerspectiveCamera(40, 4 / 3, 0.1, 40);
  c.position.set(-0.90, 2.45, -0.45);
  c.lookAt(-0.90, 1.85, -5.55);
  await renderShot(sc, c, 720, 540, 'zoom_1-6_2F_double_xi.png');
}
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
  else if (url.startsWith('/maps/')) fp = path.join(ROOT, 'art/redesign/maps', url.slice(6));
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
page.on('console', (m) => { if (m.type() === 'error') console.error('[browser]', m.text()); });
page.on('pageerror', (e) => console.error('[pageerror]', e.message));
await page.goto(`http://127.0.0.1:${port}/`, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => window.__DONE === true, null, { timeout: 240000 });
await browser.close();
server.close();
console.log('Rendered all-12 shots to', OUT_RAW, 'count=', fs.readdirSync(OUT_RAW).length);
