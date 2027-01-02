import { describe, expect, it } from 'vitest';
import { homeGuide } from '../../../src/client/play/model/install.ts';

const phone = (browser: string) =>
  `Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) ${browser}`;
const safari = (version: string) => phone(`Version/${version} Mobile/15E148 Safari/604.1`);
const guide = (ua: string, portrait = true, more = {}) =>
  homeGuide({ ua, standalone: false, touchPoints: 5, ...more }, portrait);

describe('加到主畫面要教哪一種', () => {
  it('iPhone 的 Safari：分享藏的地方跟版本、直的橫的有關', () => {
    expect(guide(safari('27.3'))).toEqual({ how: 'apple', from: 'menu' });
    expect(guide(safari('26.1'))).toEqual({ how: 'apple', from: 'more' });
    expect(guide(safari('18.6'))).toEqual({ how: 'apple', from: 'bar' });
    expect(guide(safari('27.3'), false)).toEqual({ how: 'apple', from: 'bar' });
  });

  it('iPhone 的 Chrome 也能加，iPad 說自己是 Mac 也認得出來', () => {
    expect(guide(phone('CriOS/140.0 Mobile/15E148 Safari/604.1'))).toEqual({ how: 'apple', from: 'bar' });
    const mac =
      'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Safari/605.1.15';
    expect(guide(mac)).toEqual({ how: 'apple', from: 'bar' });
    expect(guide(mac, false, { touchPoints: 0 })).toEqual({ how: 'none' });
  });

  it('Messenger 這類 App 的內建瀏覽器：先換到真正的瀏覽器', () => {
    for (const app of [
      'Mobile/15E148 [FBAN/MessengerForiOS;FBAV/500.0]',
      'Mobile/15E148 Safari Line/15.1',
      'Mobile/15E148',
    ])
      expect(guide(phone(app))).toEqual({ how: 'move', to: 'Safari' });
    expect(
      guide(
        'Mozilla/5.0 (Linux; Android 16; Pixel 9; wv) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36',
      ),
    ).toEqual({
      how: 'move',
      to: 'Chrome',
    });
  });

  it('已經從圖示打開，或是電腦：不顯示', () => {
    expect(guide(safari('27.3'), true, { standalone: true })).toEqual({ how: 'none' });
    expect(
      guide('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140 Safari/537.36'),
    ).toEqual({ how: 'none' });
    expect(
      guide('Mozilla/5.0 (Linux; Android 16; Pixel 9) AppleWebKit/537.36 Chrome/140 Mobile Safari/537.36'),
    ).toEqual({
      how: 'android',
    });
  });
});
