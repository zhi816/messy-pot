// Review stills from the real game files. Usage: node art/preview/shots.mjs jobs.json outDir
// jobs = [{name, w, h, chefs:[{wear:'egg', yaw}], az, el, d, at, fov}]. THREE_DIR = folder of three@0.170 when offline.
import { createServer } from 'node:http'; import { readFile } from 'node:fs/promises'; import { createRequire } from 'node:module';
import path from 'node:path'; import { fileURLToPath } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const mime = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary' };
const srv = createServer(async (q, r) => { try { const p = path.join(root, decodeURIComponent(q.url.split('?')[0])); const b = await readFile(p); r.writeHead(200, { 'content-type': mime[path.extname(p)] || 'application/octet-stream' }); r.end(b); } catch { r.writeHead(404); r.end(); } });
await new Promise(r => srv.listen(0, r));
const jobs = JSON.parse(await readFile(process.argv[2])), out = process.argv[3], query = process.argv[4] || '';
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const pg = await b.newPage({ viewport: { width: 1200, height: 1200 }, deviceScaleFactor: Number(process.env.DPR || 1) });
pg.on('console', m => m.type() === 'error' && console.log('[page]', m.text())); pg.on('pageerror', e => console.log('[page]', e.message));
if (process.env.THREE_DIR) await pg.route('https://cdn.jsdelivr.net/npm/three@0.170.0/**', async rt => rt.fulfill({ body: await readFile(path.join(process.env.THREE_DIR, new URL(rt.request().url()).pathname.replace('/npm/three@0.170.0/', ''))), contentType: 'text/javascript' }));
await pg.goto(`http://localhost:${srv.address().port}/art/preview/shot.html${query}`);
await pg.waitForFunction('window.ready', null, { timeout: 60000 });
for (const j of jobs) {
  await pg.setViewportSize({ width: j.w || 900, height: j.h || 900 });
  const tris = await pg.evaluate(o => window.shot(o), j);
  await pg.screenshot({ path: path.join(out, j.name + '.png') }); console.log(j.name, tris.join(' '));
}
await b.close(); srv.close();
