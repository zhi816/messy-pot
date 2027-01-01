import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

/** 加到主畫面的圖示（問題 6）。手機畫面上好不好看只能用眼睛看，這裡守「有放、放對尺寸」 */
const html = readFileSync('play.html', 'utf8');
const link = (rel: string) => new RegExp(`<link rel="${rel}"[^>]*href="([^"]+)"`).exec(html)?.[1];

/** PNG 檔頭裡寫的寬高 */
function size(path: string): [number, number] {
  const png = readFileSync(`public${path}`);
  expect(png.subarray(1, 4).toString(), path).toBe('PNG');
  return [png.readUInt32BE(16), png.readUInt32BE(20)];
}

describe('主畫面圖示（問題 6）', () => {
  it('iPhone 用的 180×180 有掛在頁面上', () => {
    expect(size(link('apple-touch-icon')!)).toEqual([180, 180]);
    expect(size(link('icon')!)).toEqual([192, 192]);
  });

  it('Android 用的清單有掛、名字對，192 和 512 的圖尺寸和寫的一樣', () => {
    const manifest = JSON.parse(readFileSync(`public${link('manifest')}`, 'utf8')) as {
      name: string;
      display: string;
      icons: { src: string; sizes: string }[];
    };
    expect(manifest.name).toBe('一鍋亂');
    expect(manifest.display).toBe('standalone');
    expect(manifest.icons.map((i) => i.sizes)).toEqual(['192x192', '512x512']);
    for (const icon of manifest.icons) expect(size(icon.src).join('x')).toBe(icon.sizes);
  });
});
