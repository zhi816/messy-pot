// Pack dolls.html, three.js and the models into one HTML file that opens anywhere, also offline.
// Usage: node art/preview/bundle.mjs out.html   Needs esbuild and three@0.170 installed in MODULES (a node_modules folder).
import { readFile, writeFile } from 'node:fs/promises'; import { createRequire } from 'node:module'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)), M = process.env.MODULES, esbuild = createRequire(M + '/x.js')('esbuild'), glb = path.join(here, '../../assets/glb');
let html = await readFile(path.join(here, 'dolls.html'), 'utf8');
let js = html.match(/<script type="module">([\s\S]*)<\/script>/)[1];
for (const [all, f] of js.matchAll(/A \+ '([^']+)'/g)) {
  const b = await readFile(path.join(glb, f));
  js = f.endsWith('.json') ? js.replace(`json(${all})`, `Promise.resolve(${JSON.stringify(JSON.parse(b))})`) : js.replace(all, `Uint8Array.from(atob('${b.toString('base64')}'), c => c.charCodeAt(0)).buffer`);
}
const out = await esbuild.build({ stdin: { contents: js, resolveDir: here }, bundle: true, minify: true, write: false, format: 'esm', target: 'es2022', alias: { 'three/addons': path.join(M, 'three/examples/jsm'), three: path.join(M, 'three/build/three.module.js') } });
html = html.replace(/<script type="importmap">.*?<\/script>\n/s, '').replace(/<script type="module">[\s\S]*<\/script>/, () => `<script type="module">${out.outputFiles[0].text.replaceAll('</script', '<\\/script')}</script>`);
await writeFile(process.argv[2], html); console.log(process.argv[2], (html.length / 1024) | 0, 'KB');
