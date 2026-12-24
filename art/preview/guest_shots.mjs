// Guest stills. Usage: node art/preview/guest_shots.mjs jobs.json outDir [query]   (DPR=2, THREE_DIR = folder of three@0.170 when the CDN is out of reach)
import { createServer } from 'node:http'; import { readFile, writeFile } from 'node:fs/promises'; import { createRequire } from 'node:module'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright'), root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const mime = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary' };
const srv = createServer(async (q, r) => { try { const p = path.join(root, decodeURIComponent(q.url.split('?')[0])), b = await readFile(p); r.writeHead(200, { 'content-type': mime[path.extname(p)] || 'application/octet-stream' }); r.end(b); } catch { r.writeHead(404); r.end(); } });
await new Promise(r => srv.listen(0, '127.0.0.1', r));
const jobs = JSON.parse(await readFile(process.argv[2])), out = process.argv[3], T = process.env.THREE_DIR;
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), pg = await b.newPage({ viewport: { width: 900, height: 900 }, deviceScaleFactor: Number(process.env.DPR || 1) });
pg.on('console', m => m.type() === 'error' && console.log('[page]', m.text())); pg.on('pageerror', e => console.log('[page]', e.message));
if (T) await pg.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**', async rt => rt.fulfill({ body: await readFile(path.join(T, new URL(rt.request().url()).pathname.replace('/npm/three@0.170.0/', ''))), contentType: 'text/javascript' }));
await pg.goto(`http://127.0.0.1:${srv.address().port}/art/preview/guests.html${process.argv[4] || ''}`); await pg.waitForFunction('window.ready', null, { timeout: 60000 });
const log = {};
for (const j of jobs) { await pg.setViewportSize({ width: j.w || 900, height: j.h || 900 }); log[j.name] = await pg.evaluate(o => window.shot(o), j); await pg.screenshot({ path: path.join(out, j.name + '.png') }); }
await writeFile(path.join(out, 'shots.json'), JSON.stringify(log)); console.log(Object.entries(log).map(([k, v]) => k + ' ' + v.tris.join(' ')).join('\n')); await b.close(); srv.close();
