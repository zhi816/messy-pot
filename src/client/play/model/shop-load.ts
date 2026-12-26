/**
 * 新店面的下載狀態：失敗自動重試，幾次都不行就停在 failed，等人按「再試一次」。
 * 不碰瀏覽器和 three.js，方便測試。
 */

export type ShopState = 'loading' | 'ready' | 'failed';

/** 第一次失敗後隔這麼久自動再試，一次比一次久 */
export const RETRY_MS: readonly number[] = [600, 2000];
/** 下載這麼久還沒好就先顯示「再試一次」；原本那次之後載完了照樣能用 */
export const SLOW_MS = 30_000;

interface Entry<T> {
  state: ShopState;
  value?: T;
  error?: unknown;
}

/** 載入卡晚這麼久才淡進來（和 styles.css 的 .card-tip 一樣）；很快載好就根本看不到 */
export const CARD_AFTER_MS = 250;
/** 卡片出現了就至少停這麼久，免得一閃而過 */
export const CARD_MIN_MS = 600;
/** 蓋了 ms 毫秒之後，現在掀開會不會讓卡片閃一下 */
export const mayReveal = (ms: number): boolean => ms < CARD_AFTER_MS || ms >= CARD_AFTER_MS + CARD_MIN_MS;

export class ShopLoader<T> {
  private readonly entries = new Map<string, Entry<T>>();

  constructor(
    private readonly fetch: (id: string) => Promise<T>,
    private readonly changed: (id: string) => void,
  ) {}

  state(id: string): ShopState | undefined {
    return this.entries.get(id)?.state;
  }
  get(id: string): T | undefined {
    return this.entries.get(id)?.value;
  }
  ids(): string[] {
    return [...this.entries.keys()];
  }

  /** 還沒要過才開始下載；失敗的不自動重來，免得畫面在兩種狀態之間跳 */
  want(id: string): void {
    if (!this.entries.has(id)) void this.run(id);
  }

  /** 回傳 true：這次的錯誤重新抓也沒用，要重開網頁 */
  retry(id: string): boolean {
    const entry = this.entries.get(id);
    if (entry?.state !== 'failed') return false;
    if (needsReload(entry.error)) return true;
    this.entries.delete(id);
    this.want(id);
    this.changed(id);
    return false;
  }

  /** 只留這幾間和還在下載的 */
  keepOnly(ids: ReadonlySet<string>): void {
    for (const [id, entry] of this.entries) {
      if (!ids.has(id) && entry.state !== 'loading') this.entries.delete(id);
    }
  }

  clear(): void {
    this.entries.clear();
  }

  private async run(id: string): Promise<void> {
    const entry: Entry<T> = { state: 'loading' };
    this.entries.set(id, entry);
    const live = () => this.entries.get(id) === entry;
    const slow = setTimeout(() => {
      if (!live() || entry.state !== 'loading') return;
      entry.state = 'failed';
      this.changed(id);
    }, SLOW_MS);
    for (let tries = 0; live(); tries++) {
      try {
        entry.value = await this.fetch(id);
        entry.state = 'ready';
        break;
      } catch (error) {
        entry.error = error;
        const wait = RETRY_MS[tries];
        if (wait === undefined) {
          entry.state = 'failed';
          break;
        }
        console.warn('new shop models did not load, trying again', error);
        await new Promise((done) => setTimeout(done, wait));
      }
    }
    clearTimeout(slow);
    if (live()) this.changed(id);
  }
}

/** 瀏覽器會記住載失敗的程式檔，同一頁再抓也是失敗 */
export const needsReload = (error: unknown): boolean =>
  error instanceof Error &&
  /dynamically imported module|importing a module script failed|unable to preload/i.test(error.message);
