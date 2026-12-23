// Second-generation chefs: viewer, dress-up mixer and tap-to-walk test. Not game code (that lives in src/).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

// a url, or the bytes themselves (single-file build)
const read = src => { const l = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder); return typeof src === 'string' ? l.loadAsync(src) : l.parseAsync(src, ''); };
export const LIMBS = ['body', 'head', 'eyes', 'armL', 'armR', 'legL', 'legR', 'lids'];   // lids = shut eyes, only shown in a blink (dolls)

// ---- same light, tone mapping and lens as the game (src/client/play/scene/stage.ts)
export function makeStage(canvas, dpr = Math.min(devicePixelRatio, 2)) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(dpr);
  renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 1.02;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene(); scene.background = new THREE.Color('#f3e3cf');
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.55;
  const hemi = new THREE.HemisphereLight('#fff4e6', '#e2c09a', 0.85); scene.add(hemi);
  const sun = new THREE.DirectionalLight('#fff0dc', 1.75); sun.position.set(-3.2, 7.5, 4.6); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -2.4, right: 2.4, top: 2.4, bottom: -2.4, near: 1, far: 18 });
  sun.shadow.bias = -0.0008; sun.shadow.normalBias = 0.02; sun.shadow.radius = 5; scene.add(sun);
  return { renderer, scene, sun, hemi, camera: new THREE.PerspectiveCamera(30, 1, 0.1, 60) };
}
// one material for everything; how shiny a place is comes with the vertices (gloss 0 = matte skin and cloth, 1 = wet yolk)
export function glossMat(roughness, o = {}) {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness, metalness: 0, ...o });
  m.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float gloss; varying float vGloss;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGloss = gloss;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vGloss;').replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, .16, vGloss);');
  };
  return m;
}
export const toyMat = glossMat(0.66);
export const eyeMat = glossMat(0.5);

export async function loadChefs(url) {
  const { scene } = await read(url);
  const parts = [];
  scene.traverse(o => {
    const u = o.userData; if (!u || !u.group) return;
    const mesh = o.isMesh ? o : o.children.find(c => c.isMesh); if (!mesh) return;
    const src = mesh.geometry, g = new THREE.BufferGeometry(), n = src.attributes.position.count;
    const vec = a => { const r = new Float32Array(n * 3); for (let i = 0; i < n; i++) { r[i * 3] = a.getX(i); r[i * 3 + 1] = a.getY(i); r[i * 3 + 2] = a.getZ(i); } return new THREE.BufferAttribute(r, 3); };
    g.setAttribute('position', vec(src.attributes.position)); g.setAttribute('normal', vec(src.attributes.normal));
    g.setIndex(Array.from(src.index.array));
    if (mesh !== o) { mesh.updateMatrix(); g.applyMatrix4(mesh.matrix); }
    const c = src.attributes.color, ao = new Float32Array(n), mix = new Float32Array(n);
    for (let i = 0; i < n; i++) { ao[i] = c ? c.getX(i) : 1; mix[i] = c ? c.getY(i) : 0; }
    parts.push({ name: u.name || o.name, ...u, geo: g, ao, mix, pivot: o.position.clone() });
  });
  return parts;
}
// kitchen files: COLOR_0 = (occlusion, palette slot / 63, 0). Returns {node name: mesh}, coloured with one venue palette
export async function loadKitchen(url, slots, pal) {
  const { scene } = await read(url), out = {}, cols = slots.map(s => new THREE.Color(pal[s] || '#ff00ff'));
  scene.updateMatrixWorld(true);
  scene.traverse(m => {
    if (!m.isMesh) return;
    const src = m.geometry, n = src.attributes.position.count, g = new THREE.BufferGeometry(), c = src.attributes.color, col = new Float32Array(n * 3);
    for (const k of ['position', 'normal']) { const r = new Float32Array(n * 3), a = src.attributes[k]; for (let i = 0; i < n; i++) { r[i * 3] = a.getX(i); r[i * 3 + 1] = a.getY(i); r[i * 3 + 2] = a.getZ(i); } g.setAttribute(k, new THREE.BufferAttribute(r, 3)); }
    g.setIndex(Array.from(src.index.array)); g.applyMatrix4(m.matrixWorld);
    for (let i = 0; i < n; i++) { const q = cols[Math.round(c.getY(i) * 63)], k = .42 + .58 * c.getX(i); col[i * 3] = q.r * k; col[i * 3 + 1] = q.g * k; col[i * 3 + 2] = q.b * k; }
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    const mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .62, metalness: 0 }));
    mesh.castShadow = mesh.receiveShadow = true; out[m.userData.piece || m.parent.userData.piece || m.parent.name || m.name] = mesh;
  });
  return out;
}
// colour = mix(slot, slot2) x warm occlusion: shadows on skin and cream stay peach, never grey
const DARK = [0.68, 0.51, 0.46];
export function paint(part, pal, gloss = {}) {
  const a = new THREE.Color(pal[part.slot] || '#ff00ff'), b = new THREE.Color(pal[part.slot2] || pal[part.slot] || '#ff00ff');
  const n = part.ao.length, out = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const m = part.mix[i], s = part.ao[i];
    out[i * 3] = (a.r + (b.r - a.r) * m) * (DARK[0] + (1 - DARK[0]) * s);
    out[i * 3 + 1] = (a.g + (b.g - a.g) * m) * (DARK[1] + (1 - DARK[1]) * s);
    out[i * 3 + 2] = (a.b + (b.b - a.b) * m) * (DARK[2] + (1 - DARK[2]) * s);
  }
  const g = part.geo.clone(), ga = gloss[part.slot] || 0, gb = gloss[part.slot2] ?? ga;
  g.setAttribute('color', new THREE.BufferAttribute(out, 3)); g.setAttribute('gloss', new THREE.BufferAttribute(part.mix.map(m => ga + (gb - ga) * m), 1)); return g;
}
// v4 ingredients: COLOR_0 = (occlusion, palette slot / 63, blend towards meta.blend[slot]), meta.gloss = how wet each slot looks
export async function loadFoods(url, meta) {
  const { scene } = await read(url), out = {}, C = s => new THREE.Color(meta.palette[s] || '#ff00ff');
  const A = meta.slots.map(C), B = meta.slots.map(s => C(meta.blend?.[s] || s)), G = meta.slots.map(s => meta.gloss?.[s] || 0), H = meta.slots.map((s, i) => meta.blend?.[s] ? meta.gloss?.[meta.blend[s]] ?? G[i] : G[i]);
  scene.updateMatrixWorld(true);
  scene.traverse(m => {
    if (!m.isMesh) return;
    const src = m.geometry, n = src.attributes.position.count, g = new THREE.BufferGeometry(), c = src.attributes.color, col = new Float32Array(n * 3), gl = new Float32Array(n);
    for (const k of ['position', 'normal']) { const r = new Float32Array(n * 3), a = src.attributes[k]; for (let i = 0; i < n; i++) { r[i * 3] = a.getX(i); r[i * 3 + 1] = a.getY(i); r[i * 3 + 2] = a.getZ(i); } g.setAttribute(k, new THREE.BufferAttribute(r, 3)); }
    g.setIndex(Array.from(src.index.array)); g.applyMatrix4(m.matrixWorld);
    for (let i = 0; i < n; i++) {
      const s = Math.round(c.getY(i) * 63), a = A[s], b = B[s], t = c.getZ(i), o = meta.blend ? c.getX(i) : 1;
      ['r', 'g', 'b'].forEach((k, j) => { col[i * 3 + j] = (a[k] + (b[k] - a[k]) * t) * (DARK[j] + (1 - DARK[j]) * o); }); gl[i] = G[s] + (H[s] - G[s]) * t;
    }
    g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setAttribute('gloss', new THREE.BufferAttribute(gl, 1));
    const mesh = new THREE.Mesh(g, meta.blend ? glossMat(.62) : new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .4 })); mesh.material.shadowSide = THREE.DoubleSide; mesh.castShadow = mesh.receiveShadow = true;
    out[m.userData.item || m.parent.userData.item || m.parent.name || m.name] = mesh;
  });
  return out;
}
export const CATS = ['hat', 'hair', 'eyes', 'mouth', 'outfit', 'acc'];
// 'hairtop' = the crown of a hairdo, squeezed flat by any hat, so it shows only on a bare head
// v4 dolls carry two sculpts of a hairdo instead: 'hair' pressed under headwear, 'hairbare' in full
export const worn = (p, wear, two = false) => p.cat === 'base' || (p.cat === 'hairtop' || p.cat === 'hairbare' ? wear.hair === p.var && !wear.hat
  : p.cat === 'hair' && two ? wear.hair === p.var && !!wear.hat : wear[p.cat] === p.var);
export class Chef {
  // wear = {hat:'egg', hair:'mushroom', ...}; palOf(cat) returns the palette used for that category
  constructor(parts, wear, palOf, glossOf = () => ({}), stride = {}, lift = {}) {   // from the json: {outfit: how far its legs swing}, {face: how far the head tips up to the camera}
    this.glossOf = glossOf; this.strides = stride; this.lifts = lift; this.two = parts.some(p => p.cat === 'hairbare');
    this.parts = parts; this.root = new THREE.Group(); this.bob = new THREE.Group(); this.root.add(this.bob);
    this.j = {}; this.rest = {}; this.meshes = {};
    for (const l of LIMBS) {
      const p = parts.find(q => q.group === l); this.rest[l] = p ? p.pivot.clone() : new THREE.Vector3();
      this.j[l] = new THREE.Group();
    }
    for (const l of LIMBS) { this.j[l].position.copy(this.rest[l]); (l === 'eyes' || l === 'lids' ? this.j.head : this.bob).add(this.j[l]); }
    this.t = 0; this.phase = 0; this.walk = 0; this.yaw = 0; this.blinkIn = 2;
    this.wear(wear, palOf);
  }
  wear(wear, palOf) {
    this.stride = this.strides[wear.outfit] ?? 1; this.lift = this.lifts[wear.eyes] ?? .12;
    for (const l of ['eyes', 'lids']) { const p = this.parts.find(q => q.group === l && q.var === wear.eyes); if (p) this.j[l].position.copy(p.pivot).sub(this.rest.head); }   // every face has its own eye height
    for (const l of LIMBS) {
      if (this.meshes[l]) { this.meshes[l].geometry.dispose(); this.meshes[l].removeFromParent(); delete this.meshes[l]; }
      const gs = this.parts.filter(p => p.group === l && worn(p, wear, this.two)).map(p => paint(p, palOf(p), this.glossOf(p)));
      if (!gs.length) continue;
      const m = new THREE.Mesh(mergeGeometries(gs), l === 'eyes' ? eyeMat : toyMat); gs.forEach(g => g.dispose());
      m.castShadow = true; m.receiveShadow = false; /* same as the game: chefs only cast */ this.j[l].add(m); this.meshes[l] = m;
    }
    this.blink(1);
  }
  blink(open) {   // 1 = open, .1 = shut
    const shut = !!this.meshes.lids && open < .5; this.j.eyes.visible = !shut; this.j.lids.visible = shut; this.j.eyes.scale.y = Math.min(1, open);
  }
  get triangles() { return Object.values(this.meshes).filter(m => m.parent.visible).reduce((s, m) => s + m.geometry.index.count / 3, 0); }
  // the same procedural walk as src/client/play/scene/chef.ts
  update(dt, moving, yaw = this.yaw) {
    this.t += dt; const t = this.t, j = this.j, r = this.rest;
    this.walk += ((moving ? 1 : 0) - this.walk) * (1 - Math.exp(-10 * dt));
    const turn = Math.atan2(Math.sin(yaw - this.yaw), Math.cos(yaw - this.yaw)); this.yaw += turn * Math.min(1, dt * 12);
    this.phase += dt * (6 + 5.5 * this.walk); this.pose(this.walk, this.phase, t);
    this.root.rotation.y = this.yaw;
    this.blinkIn -= dt; let open = 1; if (this.blinkIn < .12) open = Math.abs(this.blinkIn - .06) / .06 * .9 + .1; if (this.blinkIn <= 0) this.blinkIn = 2 + Math.random() * 3.5;
    this.blink(open);
  }
  pose(w, phase, t = 0, tilt = 1) {   // the game always lifts the face towards the camera
    const j = this.j, r = this.rest, step = Math.sin(phase), leg = step * .75 * this.stride, idle = 1 - w;
    this.bob.position.y = w * Math.abs(step) * .045 + idle * Math.sin(t * 2.2) * .006; this.bob.rotation.set(w * .06, 0, w * step * .11);
    const b = 1 + idle * Math.sin(t * 2.2) * .012; this.bob.scale.set(1 / Math.sqrt(b), b, 1 / Math.sqrt(b));
    j.legL.rotation.x = w * leg; j.legR.rotation.x = -w * leg;
    j.legL.position.y = r.legL.y + w * Math.max(0, -step) * .03 * this.stride; j.legR.position.y = r.legR.y + w * Math.max(0, step) * .03 * this.stride;
    const sw = w * step * .7, sp = .12 + idle * Math.sin(t * 2.2) * .03;
    j.armL.rotation.set(-sw, 0, sp); j.armR.rotation.set(sw, 0, -sp);
    j.head.rotation.set(-this.lift * tilt, 0, -this.bob.rotation.z * .6);
  }
}
