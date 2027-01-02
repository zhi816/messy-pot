import { readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'vite';

const dir = dirname(fileURLToPath(import.meta.url));
const outDir = resolve(dir, 'dist');
const outFile = join(outDir, 'sound-preview.html');

rmSync(outDir, { recursive: true, force: true });

const result = await build({
  root: dir,
  configFile: false,
  base: './',
  logLevel: 'warn',
  build: {
    outDir,
    emptyOutDir: true,
    assetsInlineLimit: 1024 * 1024,
    cssCodeSplit: false,
    rollupOptions: {
      input: resolve(dir, 'index.html'),
      output: {
        format: 'iife',
        inlineDynamicImports: true,
        entryFileNames: 'bundle.js',
        assetFileNames: 'bundle.[ext]',
      },
    },
  },
});

if (!result || !('output' in result)) {
  throw new Error('Vite build did not produce output bundle');
}

let html = '';
let js = '';
let css = '';

for (const item of result.output) {
  if (item.type === 'asset' && item.fileName.endsWith('.html')) {
    html = String(item.source);
  } else if (item.type === 'asset' && item.fileName.endsWith('.css')) {
    css += String(item.source);
  } else if (item.type === 'chunk' && item.isEntry) {
    js += item.code;
  }
}

if (!html) html = readFileSync(join(outDir, 'index.html'), 'utf8');

// 將外部 CSS / JS 標籤內嵌為單一離線 HTML 檔
html = html.replace(/<link[^>]+rel="stylesheet"[^>]*>/g, '');
html = html.replace(/<script[^>]+src="[^"]+"[^>]*><\/script>/g, '');

const safeCss = css.replace(/<\/style/gi, '<\\/style');
const safeJs = js.replace(/<\/script/gi, '<\\/script');

html = html.replace('</head>', `  <style>\n${safeCss}\n  </style>\n</head>`);
html = html.replace('</body>', `  <script>\n${safeJs}\n  </script>\n</body>`);

writeFileSync(outFile, html, 'utf8');
for (const item of result.output) {
  if (item.fileName !== 'sound-preview.html' && item.fileName !== 'index.html') {
    rmSync(join(outDir, item.fileName), { force: true });
  }
}
rmSync(join(outDir, 'index.html'), { force: true });

const bytes = Buffer.byteLength(html, 'utf8');
console.log(`Built ${outFile} (${bytes} bytes / ${(bytes / 1024).toFixed(1)} KB)`);
