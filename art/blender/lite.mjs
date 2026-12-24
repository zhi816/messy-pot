// Light versions for the game: same nodes, same colours, far fewer triangles.  node lite.mjs in.glb out.glb targets.json
// targets = {"node name or prefix": triangles, "*": triangles or a ratio below 1}; the longest matching prefix wins; 0 = leave the node out.
// Vertices are a subset of the full model's, so normals, occlusion and colour stay the ones that were baked on the full model: that is what makes both look alike when small.
import { readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
const { MeshoptSimplifier: M } = createRequire(process.env.MODULES ? process.env.MODULES + '/' : import.meta.url)('meshoptimizer');
await M.ready;
const [, , src, dst, plan] = process.argv, b = await readFile(src), n = b.readUInt32LE(12), g = JSON.parse(b.subarray(20, 20 + n)), bin = b.subarray(28 + n), want = JSON.parse(await readFile(plan));
const T = { 5126: Float32Array, 5121: Uint8Array, 5125: Uint32Array }, W = { SCALAR: 1, VEC3: 3, VEC4: 4 };
const get = i => { const a = g.accessors[i], v = g.bufferViews[a.bufferView], A = T[a.componentType], len = a.count * W[a.type]; const s = bin.subarray(v.byteOffset || 0, (v.byteOffset || 0) + len * A.BYTES_PER_ELEMENT); return new A(new Uint8Array(s).buffer); };
const chunks = [], views = [], acc = []; let at = 0;
const put = (a, like, extra = {}) => { const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength), pad = -u.length & 3; views.push({ buffer: 0, byteOffset: at, byteLength: u.length, target: like.target }); chunks.push(u, new Uint8Array(pad)); at += u.length + pad; acc.push({ ...like.a, bufferView: views.length - 1, count: a.length / W[like.a.type], ...extra }); return acc.length - 1; };
let before = 0, after = 0; const lines = [];
for (const nd of g.nodes) {
  const p = g.meshes[nd.mesh].primitives[0], idx = get(p.indices), pos = get(p.attributes.POSITION), nor = get(p.attributes.NORMAL), col = get(p.attributes.COLOR_0), N = pos.length / 3, tris = idx.length / 3;
  const key = Object.keys(want).filter(k => k !== '*' && nd.name.startsWith(k)).sort((x, y) => y.length - x.length)[0] ?? '*', t = want[key], goal = Math.min(tris, t < 1 ? Math.max(Math.round(tris * t), 24) : t);
  if (t === 0) { nd.gone = true; before += tris; lines.push(`${nd.name} ${tris} -> left out`); continue; }
  const at7 = new Float32Array(N * 7); for (let i = 0; i < N; i++) { for (let k = 0; k < 3; k++) at7[i * 7 + k] = nor[i * 3 + k]; for (let k = 0; k < 4; k++) at7[i * 7 + 3 + k] = col[i * 4 + k] / 255; }
  // weights: normals, occlusion, colour slot (a change of slot is a hard edge) or blend, blend
  const slots = nd.extras.item ? 6 : 1, fixed = [], free = []; for (let i = 0; i < idx.length; i += 3) (col[idx[i] * 4 + 3] ? free : fixed).push(idx[i], idx[i + 1], idx[i + 2]);      // alpha 0 = keep as it is
  const left = Math.min(Math.max(goal * 3 - fixed.length, 3), free.length); let out = []; if (free.length) [out] = M.simplifyWithAttributes(Uint32Array.from(free), pos, 3, at7, 7, [.25, .25, .25, .35, slots, .8, 0], null, left, 1, ['Prune']);
  if (out.length > left * 1.15) [out] = M.simplifyWithAttributes(out, pos, 3, at7, 7, [.05, .05, .05, .1, .2, .2, 0], null, left, 1, ['Prune']);
  out = Uint32Array.from([...fixed, ...out]); for (let i = 3; i < col.length; i += 4) col[i] = 255;
  const ids = [...new Set(out)].sort((x, y) => x - y), re = new Map(ids.map((v, i) => [v, i])), pick = (a, w) => { const r = new a.constructor(ids.length * w); ids.forEach((v, i) => { for (let k = 0; k < w; k++) r[i * w + k] = a[v * w + k]; }); return r; };
  const P = pick(pos, 3), lo = [9, 9, 9], hi = [-9, -9, -9]; P.forEach((v, i) => { lo[i % 3] = Math.min(lo[i % 3], v); hi[i % 3] = Math.max(hi[i % 3], v); });
  p.attributes = { POSITION: put(P, { target: 34962, a: { componentType: 5126, type: 'VEC3' } }, { min: lo, max: hi }), NORMAL: put(pick(nor, 3), { target: 34962, a: { componentType: 5126, type: 'VEC3' } }), COLOR_0: put(pick(col, 4), { target: 34962, a: { componentType: 5121, type: 'VEC4', normalized: true } }) };
  p.indices = put(Uint32Array.from(out, v => re.get(v)), { target: 34963, a: { componentType: 5125, type: 'SCALAR' } }); before += tris; after += out.length / 3; lines.push(`${nd.name} ${tris} -> ${out.length / 3}${fixed.length ? ` (${fixed.length / 3} kept)` : ''}`);
}
if (g.nodes.some(q => q.gone)) { g.nodes = g.nodes.filter(q => !q.gone); g.meshes = g.nodes.map((q, i) => { const m = g.meshes[q.mesh]; q.mesh = i; return m; }); g.scenes[0].nodes = g.nodes.map((q, i) => i); }
Object.assign(g, { accessors: acc, bufferViews: views, buffers: [{ byteLength: at }] });
let js = JSON.stringify(g); js += ' '.repeat(-Buffer.byteLength(js) & 3); const J = Buffer.from(js), h = Buffer.alloc(20), k = Buffer.alloc(8);
h.writeUInt32LE(0x46546C67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(28 + J.length + at, 8); h.writeUInt32LE(J.length, 12); h.writeUInt32LE(0x4E4F534A, 16); k.writeUInt32LE(at, 0); k.writeUInt32LE(0x004E4942, 4);
await writeFile(dst, Buffer.concat([h, J, k, ...chunks])); if (process.argv.includes('-v')) console.log(lines.join('\n')); console.log('LITE', before, '->', after);
