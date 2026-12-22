import { describe, expect, it, vi } from 'vitest';
import { createInvite, type InviteParts } from '../../../src/client/platform/invite.ts';

function setup(at: string, nav: ReturnType<InviteParts['navigator']> = {}, legacy = true) {
  let href = at;
  const legacyCopy = vi.fn(() => legacy);
  const replaceUrl = vi.fn((url: string) => {
    href = new URL(url, href).href;
  });
  const invite = createInvite({
    location: () => new URL(href),
    replaceUrl,
    navigator: () => nav,
    legacyCopy,
  });
  return { invite, legacyCopy, replaceUrl, href: () => href };
}

const named = (name: string) => Object.assign(new Error(name), { name });
const IN_ROOM = 'https://pot.test/r/AB2C?net=bad#s=secret-seat';

describe('邀請', () => {
  it('分享的連結不含座位憑證與除錯參數', async () => {
    const share = vi.fn(async (_data?: ShareData) => {});
    const { invite } = setup(IN_ROOM, { share });
    expect(invite.link('AB2C')).toBe('https://pot.test/r/AB2C');
    expect(await invite.share('AB2C')).toBe('shared');
    expect(share.mock.calls[0]![0]).toMatchObject({ title: '一鍋亂', url: 'https://pot.test/r/AB2C' });
    expect(JSON.stringify(share.mock.calls)).not.toContain('secret-seat');
  });

  it('取消分享不當成失敗，也不偷偷複製', async () => {
    const writeText = vi.fn(async () => {});
    const { invite, legacyCopy } = setup(IN_ROOM, {
      share: () => Promise.reject(named('AbortError')),
      clipboard: { writeText } as unknown as Clipboard,
    });
    expect(await invite.share('AB2C')).toBe('cancelled');
    expect(writeText).not.toHaveBeenCalled();
    expect(legacyCopy).not.toHaveBeenCalled();
  });

  it('沒有分享面板、或分享失敗：複製連結', async () => {
    const writeText = vi.fn(async (_text: string) => {});
    const clipboard = { writeText } as unknown as Clipboard;
    expect(await setup(IN_ROOM, { clipboard }).invite.share('AB2C')).toBe('copied');
    const refused = { clipboard, share: () => Promise.reject(named('NotAllowedError')) };
    expect(await setup(IN_ROOM, refused).invite.share('AB2C')).toBe('copied');
    const cannot = { clipboard, share: async () => {}, canShare: () => false };
    expect(await setup(IN_ROOM, cannot).invite.share('AB2C')).toBe('copied');
    expect(writeText.mock.calls).toEqual(Array(3).fill(['https://pot.test/r/AB2C']));
  });

  it('clipboard 不能用時退到舊方法；都不行才算失敗', async () => {
    const clipboard = { writeText: () => Promise.reject(named('NotAllowedError')) } as unknown as Clipboard;
    const ok = setup(IN_ROOM, { clipboard });
    expect(await ok.invite.share('AB2C')).toBe('copied');
    expect(ok.legacyCopy).toHaveBeenCalledWith('https://pot.test/r/AB2C');
    expect(await setup(IN_ROOM, {}, false).invite.share('AB2C')).toBe('failed');
  });

  it('從網址讀房號：寬鬆接受小寫，其他路徑都是 null', () => {
    const room = (path: string) => setup(`https://pot.test${path}`).invite.roomFromUrl();
    expect(room('/r/ab2c')).toBe('AB2C');
    expect(room('/r/AB2C/?fbclid=1')).toBe('AB2C');
    for (const path of ['/', '/r/', '/r/AB0C', '/r/AB2CD', '/x/AB2C', '/r/%E0%A4%A']) {
      expect(room(path)).toBeNull();
    }
  });

  it('改網址：同房保留座位憑證，換房或離開就清掉', () => {
    const t = setup(IN_ROOM);
    t.invite.setUrl('AB2C');
    expect(t.replaceUrl).not.toHaveBeenCalled();
    t.invite.setUrl('XY34');
    expect(t.href()).toBe('https://pot.test/r/XY34?net=bad');
    const u = setup(IN_ROOM);
    u.invite.setUrl(null);
    expect(u.href()).toBe('https://pot.test/?net=bad');
  });

  it('瀏覽器拒絕改網址時不丟例外', () => {
    const invite = createInvite({
      location: () => new URL(IN_ROOM),
      replaceUrl: () => {
        throw named('SecurityError');
      },
      navigator: () => ({}),
      legacyCopy: () => true,
    });
    expect(() => invite.setUrl(null)).not.toThrow();
  });
});
