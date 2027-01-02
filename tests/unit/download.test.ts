import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { basename, dirname, relative, resolve } from 'node:path';
import { gzipSync } from 'node:zlib';
import { describe, expect, it } from 'vitest';

const ROOT = resolve('.');
const SRC_DIR = resolve(ROOT, 'src');
const GLB_DIR = resolve(ROOT, 'assets/glb');
const IMPORT_RE = /from\s+['"]([^'"]+\.glb)\?url['"]/g;

function walkSource(dir: string): string[] {
  const out: string[] = [];
  for (const entry of readdirSync(dir)) {
    const full = resolve(dir, entry);
    const st = statSync(full);
    if (st.isDirectory()) out.push(...walkSource(full));
    else if (/\.(ts|tsx)$/.test(entry)) out.push(full);
  }
  return out;
}

interface GlbRef {
  sourceFile: string;
  specifier: string;
  absPath: string;
  relPath: string;
  relFromGlb: string;
}

function collectGlbImports(files: readonly string[]): GlbRef[] {
  const refs: GlbRef[] = [];
  for (const file of files) {
    const text = readFileSync(file, 'utf8');
    for (const match of text.matchAll(IMPORT_RE)) {
      const specifier = match[1]!;
      const absPath = resolve(dirname(file), specifier);
      refs.push({
        sourceFile: relative(ROOT, file),
        specifier,
        absPath,
        relPath: relative(ROOT, absPath),
        relFromGlb: relative(GLB_DIR, absPath),
      });
    }
  }
  return refs;
}

function gzipKb(absPath: string): number {
  return gzipSync(readFileSync(absPath)).length / 1024;
}

describe('W38：GLB 模型精簡版與登記檢查', () => {
  const allRefs = collectGlbImports(walkSource(SRC_DIR));

  it('src/ 引用的每個 .glb 都存在、優先使用 -lite 版本，而且有登記', () => {
    expect(allRefs.length).toBeGreaterThan(0);

    const manifest = JSON.parse(readFileSync(resolve(GLB_DIR, 'manifest.json'), 'utf8')) as {
      files: Record<string, unknown>;
    };
    const registerDoc = readFileSync(resolve(ROOT, 'docs/art/ASSET_REGISTER.md'), 'utf8');
    const failures: string[] = [];

    for (const ref of allRefs) {
      if (!existsSync(ref.absPath)) {
        failures.push(`${ref.sourceFile}: 找不到模型檔 ${ref.relPath}`);
        continue;
      }

      // 若同目錄同時存在精細版與 -lite 版，必須改用 -lite
      const name = basename(ref.absPath);
      const dir = dirname(ref.absPath);
      if (!name.endsWith('-lite.glb')) {
        const liteName = name.replace(/\.glb$/, '-lite.glb');
        if (existsSync(resolve(dir, liteName))) {
          failures.push(`${ref.sourceFile}: 有精簡版 ${liteName}，不能匯入精細版 ${ref.relPath}`);
        }
      }

      // 舊版 3 檔列在 assets/glb/manifest.json；新版 6 檔各有同目錄 .json 且列在 ASSET_REGISTER.md
      const inManifest = Object.hasOwn(manifest.files, ref.relFromGlb);
      const siblingJson = resolve(dir, `${name.replace(/(-lite)?\.glb$/, '')}.json`);
      const hasSiblingJson = existsSync(siblingJson);
      const inRegister = registerDoc.includes(name);
      if (!inManifest && (!hasSiblingJson || !inRegister)) {
        failures.push(
          `${ref.sourceFile}: ${ref.relPath} 未登記（manifest=${inManifest}, ${basename(siblingJson)}=${hasSiblingJson}, ASSET_REGISTER=${inRegister}）`,
        );
      }
    }

    expect(failures, failures.join('\n')).toEqual([]);
  });

  it('印出開局（assets.ts）與店面關卡（theme.ts）的 GLB gzip 大小並確認低於 5 MB', () => {
    const startupRefs = collectGlbImports([resolve(SRC_DIR, 'client/play/scene/assets.ts')]);
    const themeRefs = collectGlbImports([resolve(SRC_DIR, 'client/play/scene/theme.ts')]);

    const summarize = (label: string, refs: readonly GlbRef[]) => {
      let total = 0;
      const lines: string[] = [];
      for (const ref of refs) {
        const kb = gzipKb(ref.absPath);
        total += kb;
        lines.push(`  - ${ref.relPath}: ${kb.toFixed(1)} KB gzip`);
      }
      console.log(`[W38] ${label}: ${total.toFixed(1)} KB gzip\n${lines.join('\n')}`);
      return total;
    };

    const startupKb = summarize('開局就下載 (assets.ts)', startupRefs);
    const themeKb = summarize('進新店面關卡才下載 (theme.ts)', themeRefs);
    expect(startupKb).toBeGreaterThan(0);
    expect(themeKb).toBeGreaterThan(0);
    expect(startupKb + themeKb).toBeLessThan(5120);
  });
});
