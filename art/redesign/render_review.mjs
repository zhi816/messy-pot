// Headless WebGL Three.js renderer matching src/client/play/scene/stage.ts & library.ts exactly.
// Renders Batch 1 shared objects, all 12 Batch 2 shops at 667x325 mobile camera, and zoomed QA closeups.
// Run: node art/redesign/render_review.mjs [roundLabel]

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

const ROUND = process.argv[2] || 'r1';
const OUT_RAW = path.join('/tmp/redesign-renders', ROUND);
fs.mkdirSync(path.join(OUT_RAW, 'shops'), { recursive: true });
fs.mkdirSync(path.join(OUT_RAW, 'qa'), { recursive: true });
fs.mkdirSync(path.join(OUT_RAW, 'shared'), { recursive: true });

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.glb': 'model/gltf-binary',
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

const DARK = [0.68, 0.51, 0.46];
const TILE = 0.75;
const FOV = 30;
const PITCH = (50 * Math.PI) / 180;

function hexToLin(hex) {
  const v = parseInt(hex.slice(1), 16);
  const f = (s) => {
    const x = ((v >> s) & 255) / 255;
    return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
  };
  return [f(16), f(8), f(0)];
}

function makeGlazedMat(transparent = false) {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.64, metalness: 0, side: THREE.DoubleSide });
  m.shadowSide = THREE.DoubleSide;
  if (transparent) { m.transparent = true; m.opacity = 0.85; }
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\\nattribute float gloss;\\nvarying float vGloss;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\\nvGloss = gloss;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\\nvarying float vGloss;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\\nroughnessFactor = mix(roughnessFactor, 0.16, vGloss);');
  };
  return m;
}

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
document.body.appendChild(renderer.domElement);

const pmrem = new THREE.PMREMGenerator(renderer);
const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
const mat = makeGlazedMat();
const loader = new GLTFLoader();

async function loadBundle(name) {
  const [gltf, book] = await Promise.all([
    loader.loadAsync('/glb/' + name + '.glb'),
    fetch('/glb/' + name + '.json').then((r) => r.json()),
  ]);
  const table = book.slots.map((slot) => {
    const second = book.blend?.[slot];
    const ga = book.gloss?.[slot] ?? 0;
    return {
      a: hexToLin(book.palette[slot] ?? '#ff00ff'),
      b: hexToLin(book.palette[second ?? slot] ?? '#ff00ff'),
      ga,
      gb: second ? (book.gloss?.[second] ?? ga) : ga,
    };
  });
  const parts = {};
  gltf.scene.traverse((node) => {
    if (node instanceof THREE.Mesh || !node.userData || Object.keys(node.userData).length === 0) return;
    const mesh = node.children.find((c) => c instanceof THREE.Mesh);
    if (!(mesh instanceof THREE.Mesh)) return;
    const g = mesh.geometry.clone();
    const pos = g.attributes.position;
    const tag = g.attributes.color;
    const n = pos.count;
    const col = new Float32Array(n * 3);
    const gl = new Float32Array(n);
    for (let v = 0; v < n; v++) {
      const ao = tag ? tag.getX(v) : 1;
      const sIdx = Math.round((tag ? tag.getY(v) : 0) * 63);
      const mix = tag ? tag.getZ(v) : 0;
      const e = table[sIdx] || table[0];
      for (let k = 0; k < 3; k++) {
        col[v * 3 + k] = (e.a[k] + (e.b[k] - e.a[k]) * mix) * (DARK[k] + (1 - DARK[k]) * ao);
      }
      gl[v] = e.ga + (e.gb - e.ga) * mix;
    }
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    g.setAttribute('gloss', new THREE.BufferAttribute(gl, 1));
    parts[node.userData.name || node.name] = g;
  });
  return { parts, book };
}

function makeScene(bgHex = '#efe6d4', night = false) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(bgHex);
  scene.environment = envTex;
  scene.environmentIntensity = night ? 0.55 : 0.72;
  const sky = new THREE.HemisphereLight(night ? '#95a5cf' : '#fff4e6', night ? '#7a5c46' : '#e2c09a', night ? 1.05 : 0.90);
  scene.add(sky);
  const sun = new THREE.DirectionalLight(night ? '#ffe0b3' : '#fff0dc', night ? 1.85 : 1.78);
  sun.position.set(7.5, 13.5, 8.5);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.near = 1;
  sun.shadow.camera.far = 45;
  const sd = 12;
  sun.shadow.camera.left = -sd; sun.shadow.camera.right = sd;
  sun.shadow.camera.top = sd; sun.shadow.camera.bottom = -sd;
  sun.shadow.bias = -0.0005;
  scene.add(sun);
  if (night) {
    const rim = new THREE.PointLight('#ffcb6b', 9.0, 18, 1.25);
    rim.position.set(0, 2.8, 0.8);
    scene.add(rim);
  }
  return scene;
}

function addGeo(scene, g, pos = [0,0,0], rotY = 0, scale = 1, shadow = true) {
  if (!g) return null;
  const m = new THREE.Mesh(g, mat);
  m.position.set(pos[0], pos[1], pos[2]);
  m.rotation.y = (rotY * Math.PI) / 180;
  if (Array.isArray(scale)) m.scale.set(scale[0], scale[1], scale[2]);
  else m.scale.setScalar(scale);
  m.castShadow = shadow;
  m.receiveShadow = shadow;
  scene.add(m);
  return m;
}

function addStudioFloor(scene, w = 20, d = 20, hex = '#eee3cf') {
  const geo = new THREE.PlaneGeometry(w, d);
  const gm = new THREE.MeshStandardMaterial({ color: hex, roughness: 0.85, metalness: 0 });
  const mesh = new THREE.Mesh(geo, gm);
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = -0.002;
  mesh.receiveShadow = true;
  scene.add(mesh);
}

function renderCam(scene, w, h, target, dist, pitchDeg = 50, yawDeg = 0, fov = FOV) {
  renderer.setPixelRatio(1);
  renderer.setSize(w, h, false);
  const cam = new THREE.PerspectiveCamera(fov, w / h, 0.1, 100);
  const p = (pitchDeg * Math.PI) / 180;
  const y = (yawDeg * Math.PI) / 180;
  cam.position.set(
    target[0] + dist * Math.cos(p) * Math.sin(y),
    target[1] + dist * Math.sin(p),
    target[2] + dist * Math.cos(p) * Math.cos(y),
  );
  cam.lookAt(target[0], target[1], target[2]);
  renderer.render(scene, cam);
  return renderer.domElement.toDataURL('image/png');
}

function fitDist(spanW, spanD, w, h, pitchDeg = 50, fov = FOV, margin = 1.12) {
  const aspect = w / h;
  const vFov = (fov * Math.PI) / 180;
  const hFov = 2 * Math.atan(Math.tan(vFov / 2) * aspect);
  const p = (pitchDeg * Math.PI) / 180;
  const dw = (spanW * margin) / (2 * Math.tan(hFov / 2));
  const dd = (spanD * Math.sin(p) * margin) / (2 * Math.tan(vFov / 2));
  return Math.max(dw, dd) + spanD * 0.18;
}

const wx = (W, col) => (col - (W - 1) / 2) * TILE;
const wz = (H, row) => (row - (H - 1) / 2) * TILE;

window.__api = {
  async init() {
    this.tables = await loadBundle('tables');
    this.wares = await loadBundle('wares');
    this.equip = await loadBundle('equipment');
    this.foods = await loadBundle('foods');
    this.shops = {};
    for (const id of ['1-1','1-2','1-3','1-4','1-5','1-6','2-1','2-2','2-3','2-4','2-5','2-6']) {
      this.shops[id] = await loadBundle('shops/' + id);
    }
    return true;
  },

  renderSingleItem(bundleKey, name, w = 360, h = 280, pitchDeg = 40, yawDeg = 18, bg = '#e4d7c1', distMul = 1.18) {
    const b = this[bundleKey];
    const g = b.parts[name];
    if (!g) throw new Error('Missing ' + bundleKey + '.' + name);
    const scene = makeScene(bg);
    addStudioFloor(scene, 8, 8, '#d9cab0');
    addGeo(scene, g, [0, 0, 0]);
    g.computeBoundingBox();
    const bb = g.boundingBox;
    const sz = new THREE.Vector3(); bb.getSize(sz);
    const ct = new THREE.Vector3(); bb.getCenter(ct);
    const maxSpan = Math.max(sz.x, sz.z, sz.y * 1.15);
    const d = Math.max(0.55, fitDist(maxSpan * 1.1, maxSpan * 1.1, w, h, pitchDeg, 30, distMul));
    return renderCam(scene, w, h, [ct.x, ct.y * 0.92, ct.z], d, pitchDeg, yawDeg, 30);
  },

  renderShop(id, mode = 'full', w = 667, h = 325) {
    const b = this.shops[id];
    const { size: [W, H], screens, grid } = b.book;
    const night = id === '1-6';
    const scene = makeScene(night ? '#222738' : '#e8dfd0', night);

    let zoneKey = 'shop_' + id;
    let rect = [0, 0, W, H];
    if (mode === 'z0') { zoneKey = 'shop_' + id + '_z0'; rect = screens[0]; }
    else if (mode === 'z1') { zoneKey = 'shop_' + id + '_z1'; rect = screens[1]; }

    if (b.parts[zoneKey]) {
      addGeo(scene, b.parts[zoneKey], [0, 0, 0], 0, 1, true);
    } else {
      // fallback draw both
      for (const k of Object.keys(b.parts)) addGeo(scene, b.parts[k], [0, 0, 0], 0, 1, true);
    }

    // Place ONLY key architectural-companion separate objects (stairs X, dumbwaiter V, scooters k) in preview for spatial alignment QA!
    const [rx, ry, rw, rh] = rect;
    const inRect = (x, y) => x >= rx && x < rx + rw && y >= ry && y < ry + rh;
    if (id === '1-5' || id === '1-6') {
      if (inRect(12, 7)) addGeo(scene, this.equip.parts.eq_stairs_4, [wx(W, 12.5), 0, wz(H, 7)], 0, 1, true);
      if (inRect(1, 7)) addGeo(scene, this.equip.parts.eq_dumbwaiter, [wx(W, 1.5), 0, wz(H, 7)], 0, 1, true);
    }
    if (id === '2-6' && inRect(5, 7)) {
      addGeo(scene, this.equip.parts.eq_stairs_4_breakfast, [wx(W, 5.5), 0, wz(H, 7)], 0, 1, true);
    }
    if (id === '2-3') {
      addGeo(scene, this.equip.parts.eq_scooter_rider, [wx(W, 0), -0.02, wz(H, 2)], 0, 0.92, true);
      addGeo(scene, this.equip.parts.eq_scooter_parked, [wx(W, 0), -0.02, wz(H, 4)], 180, 0.92, true);
    }
    if (id === '2-5' && inRect(11, 3)) {
      addGeo(scene, this.equip.parts.eq_stall_rack, [wx(W, 11), 0, wz(H, 3)], 0, 1, true);
      addGeo(scene, this.equip.parts.eq_stall_rack, [wx(W, 12), 0, wz(H, 3)], 0, 1, true);
    }

    const cx = wx(W, rx + (rw - 1) / 2);
    const cz = wz(H, ry + (rh - 1) / 2);
    const spanW = rw * TILE + (id === '2-5' && mode === 'z1' ? 1.8 : 0.9);
    const spanD = rh * TILE + 1.0;
    const dist = fitDist(spanW, spanD, w, h, 50, FOV, 1.15);
    return renderCam(scene, w, h, [cx, 0.28, cz], dist, 50, 0, FOV);
  },

  renderStaged(key, w = 840, h = 500) {
    const scene = makeScene('#efe6d4');
    addStudioFloor(scene, 14, 14, '#e6dac4');
    if (key === 'qa_bowl_vs_plate') {
      addGeo(scene, this.wares.parts.ware_plate_ref, [-0.62, 0, 0.14]);
      addGeo(scene, this.wares.parts.ware_soup_bowl_075, [-0.20, 0, 0.14]);
      addGeo(scene, this.wares.parts.ware_soup_bowl, [0.20, 0, 0.14]);
      addGeo(scene, this.wares.parts.ware_soup_bowl_085, [0.62, 0, 0.14]);
      addGeo(scene, this.wares.parts.ware_soup_bowl_dirty, [-0.45, 0, -0.32]);
      addGeo(scene, this.wares.parts.ware_soup_bowl_dirty_stack_3, [0.0, 0, -0.32]);
      addGeo(scene, this.wares.parts.ware_soup_bowl_stack_4, [0.46, 0, -0.32]);
      return renderCam(scene, w, h, [0, 0.08, -0.08], 2.55, 36, 12, 32);
    }
    if (key === 'qa_tray_bag_box') {
      addGeo(scene, this.wares.parts.ware_plate_ref, [-0.68, 0, 0.18]);
      addGeo(scene, this.wares.parts.ware_tray_large, [-0.14, 0, 0.18]);
      addGeo(scene, this.wares.parts.ware_paper_bag_open, [0.38, 0, 0.18]);
      addGeo(scene, this.wares.parts.ware_takeout_box_open, [0.88, 0, 0.18]);
      addGeo(scene, this.foods.parts.dish_sandwich, [-0.48, 0, -0.28]);
      addGeo(scene, this.foods.parts.dish_rice_ball, [0.0, 0, -0.28]);
      addGeo(scene, this.foods.parts.dish_egg_crepe, [0.48, 0, -0.28]);
      addGeo(scene, this.foods.parts.dish_radish_cake, [0.94, 0, -0.28]);
      return renderCam(scene, w, h, [0.12, 0.08, -0.04], 3.15, 42, 0, 32);
    }
    if (key === 'qa_tables_lineup') {
      addGeo(scene, this.tables.parts.table_solo, [-2.55, 0, 0]);
      addGeo(scene, this.tables.parts.chair_solo, [-2.55, 0, 0.65], 180);
      addGeo(scene, this.tables.parts.table_round_2, [-1.50, 0, 0]);
      addGeo(scene, this.tables.parts.chair_2, [-1.50, 0, 0.65], 180);
      addGeo(scene, this.tables.parts.table_long_4, [0.0, 0, 0]);
      addGeo(scene, this.tables.parts.chair_4, [-0.4, 0, 0.65], 180);
      addGeo(scene, this.tables.parts.chair_4, [0.4, 0, 0.65], 180);
      addGeo(scene, this.tables.parts.table_long_6, [2.15, 0, 0]);
      addGeo(scene, this.tables.parts.chair_6, [1.45, 0, 0.65], 180);
      addGeo(scene, this.tables.parts.chair_6, [2.85, 0, 0.65], 180);
      addGeo(scene, this.tables.parts.table_feast_6, [0.2, 0, -1.55]);
      addGeo(scene, this.tables.parts.chair_feast, [-0.55, 0, -0.92]);
      addGeo(scene, this.tables.parts.chair_feast, [0.2, 0, -0.92]);
      addGeo(scene, this.tables.parts.chair_feast, [0.95, 0, -0.92]);
      return renderCam(scene, w, h, [0.15, 0.25, -0.45], 9.2, 46, 0, 32);
    }
    if (key === 'qa_2_3_arcade') {
      const b = this.shops['2-3'];
      const [W, H] = b.book.size;
      addGeo(scene, b.parts['shop_2-3']);
      addGeo(scene, this.equip.parts.eq_scooter_rider, [wx(W, 0), -0.02, wz(H, 2)], 0, 0.92);
      addGeo(scene, this.equip.parts.eq_scooter_parked, [wx(W, 0), -0.02, wz(H, 4)], 180, 0.92);
      return renderCam(scene, w, h, [wx(W, 1.8), 0.35, wz(H, 3.6)], 9.6, 44, -22, 32);
    }
    if (key === 'qa_2_5_gate') {
      const b = this.shops['2-5'];
      const [W, H] = b.book.size;
      addGeo(scene, b.parts['shop_2-5_z1']);
      addGeo(scene, this.equip.parts.eq_stall_rack, [wx(W, 11), 0, wz(H, 3)]);
      addGeo(scene, this.equip.parts.eq_stall_rack, [wx(W, 12), 0, wz(H, 3)]);
      return renderCam(scene, w, h, [wx(W, 14.5), 0.72, wz(H, 4.0)], 9.2, 34, -36, 32);
    }
    if (key === 'qa_1_6_stairs_night') {
      const b = this.shops['1-6'];
      const [W, H] = b.book.size;
      const sc = makeScene('#222738', true);
      addGeo(sc, b.parts['shop_1-6_z1']);
      addGeo(sc, this.equip.parts.eq_stairs_4, [wx(W, 12.5), 0, wz(H, 7)]);
      addGeo(sc, this.equip.parts.eq_dumbwaiter, [wx(W, 1.5), 0, wz(H, 7)]);
      addGeo(sc, this.tables.parts.table_feast_6, [wx(W, 7), 0, wz(H, 11)]);
      return renderCam(sc, w, h, [wx(W, 8.2), 0.38, wz(H, 9.6)], 13.5, 48, 0, 32);
    }
    if (key === 'qa_cooler_drinks') {
      addGeo(scene, this.equip.parts.eq_cooler, [-1.45, 0, 0]);
      addGeo(scene, this.equip.parts.eq_winter_melon_machine, [-0.55, 0, 0]);
      addGeo(scene, this.equip.parts.eq_soy_milk_machine, [0.35, 0, 0]);
      addGeo(scene, this.equip.parts.eq_black_tea_machine, [1.25, 0, 0]);
      return renderCam(scene, w, h, [-0.1, 0.55, 0.0], 5.6, 28, 12, 32);
    }
    if (key === 'qa_1_5_stairs_pair') {
      const b = this.shops['1-5'];
      const [W, H] = b.book.size;
      addGeo(scene, b.parts['shop_1-5_z0']);
      addGeo(scene, this.equip.parts.eq_stairs_4, [wx(W, 12.5), 0, wz(H, 7)]);
      addGeo(scene, this.equip.parts.eq_dumbwaiter, [wx(W, 1.5), 0, wz(H, 7)]);
      return renderCam(scene, w, h, [wx(W, 12.5), 0.45, wz(H, 6.4)], 7.2, 38, -14, 32);
    }
    throw new Error('Unknown staged view: ' + key);
  }
};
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
  let filePath = null;
  if (url.startsWith('/nm/')) filePath = path.join(NODE_MODS, url.slice(4));
  else if (url.startsWith('/glb/')) filePath = path.join(ROOT, 'assets/glb/redesign', url.slice(5));
  if (!filePath || !fs.existsSync(filePath)) {
    res.writeHead(404); res.end('not found: ' + url); return;
  }
  const ext = path.extname(filePath);
  res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
  fs.createReadStream(filePath).pipe(res);
});

await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
const { port } = server.address();
const baseUrl = `http://127.0.0.1:${port}/`;

const browser = await chromium.launch({
  executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true,
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});

const page = await browser.newPage({ viewport: { width: 1024, height: 640 } });
page.on('console', (m) => { if (m.type() === 'error') console.error('[page error]', m.text()); });
page.on('pageerror', (e) => console.error('[pageerror]', e.message));
await page.goto(baseUrl);
await page.waitForFunction(() => Boolean(window.__api));
await page.evaluate(() => window.__api.init());

function savePng(dataUrl, rel) {
  const b64 = dataUrl.replace(/^data:image\/png;base64,/, '');
  fs.writeFileSync(path.join(OUT_RAW, rel), Buffer.from(b64, 'base64'));
}

// 1) All 12 shops at 667x325 mobile game view (plus z0/z1 for 2-zone/2-floor shops!)
const multiZone = { '1-4': ['z0', 'z1'], '1-5': ['z0', 'z1'], '1-6': ['z0', 'z1'], '2-5': ['z0', 'z1'], '2-6': ['z0', 'z1'] };
for (const id of ['1-1','1-2','1-3','1-4','1-5','1-6','2-1','2-2','2-3','2-4','2-5','2-6']) {
  if (multiZone[id]) {
    for (const z of multiZone[id]) {
      const url = await page.evaluate(({ id, z }) => window.__api.renderShop(id, z, 667, 325), { id, z });
      savePng(url, `shops/${id}_${z}_667x325.png`);
    }
    console.log(`rendered shop ${id} (z0 + z1 @ 667x325)`);
  } else {
    const url = await page.evaluate(({ id }) => window.__api.renderShop(id, 'full', 667, 325), { id });
    savePng(url, `shops/${id}_667x325.png`);
    console.log(`rendered shop ${id} (@ 667x325)`);
  }
}

// 2) Staged QA closeups
for (const k of ['qa_bowl_vs_plate','qa_tray_bag_box','qa_tables_lineup','qa_2_3_arcade','qa_2_5_gate','qa_1_6_stairs_night','qa_cooler_drinks','qa_1_5_stairs_pair']) {
  const url = await page.evaluate((k) => window.__api.renderStaged(k, 840, 500), k);
  savePng(url, `qa/${k}.png`);
  console.log(`rendered ${k}`);
}

// 3) Individual shared object thumbnails for overview sheets
const manifests = await page.evaluate(() => ({
  tables: Object.keys(window.__api.tables.parts),
  wares: Object.keys(window.__api.wares.parts),
  equip: Object.keys(window.__api.equip.parts),
  foods: Object.keys(window.__api.foods.parts),
}));
for (const [bundle, names] of Object.entries(manifests)) {
  for (const name of names) {
    const pitch = bundle === 'foods' ? 44 : (name.includes('cooler') || name.includes('machine') || name.includes('sign') || name.includes('scooter') || name.includes('rack') || name.includes('dumbwaiter') ? 28 : 38);
    const url = await page.evaluate(({ bundle, name, pitch }) => window.__api.renderSingleItem(bundle, name, 320, 250, pitch, 18), { bundle, name, pitch });
    savePng(url, `shared/${bundle}__${name}.png`);
  }
  console.log(`rendered ${bundle} (${names.length} items)`);
}

await browser.close();
server.close();
console.log(`DONE -> ${OUT_RAW}`);
