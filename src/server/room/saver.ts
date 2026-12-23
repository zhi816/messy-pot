import type { SaveState } from '../../shared/protocol.ts';
import { withTimeout } from '../async.ts';
import { SERVER } from '../config.ts';
import { type RunRecord, readOldBests, writeRun } from '../db/runs.ts';
import { errorText, log } from '../log.ts';
import { time } from '../time.ts';

interface Pending {
  run: RunRecord;
  tries: number;
  /** 下次重試的真實時間（毫秒） */
  nextAt: number;
}

const PREFIX = 'run:';

/**
 * 把結果寫進資料庫，寫成功之前不放手：先存在房間自己的儲存空間，失敗就用鬧鐘一直重試，
 * 房間重啟也不會掉（docs/design/BENCHMARK.md §7：紀錄不見等於重大錯誤）。
 */
export class Saver {
  private readonly pending = new Map<string, Pending>();
  private readonly busy = new Set<string>();

  constructor(
    private readonly kv: SyncKvStorage,
    private readonly db: D1Database,
    /** 查到舊紀錄、寫完、或放棄時通知房間 */
    private readonly report: (run: RunRecord, state: SaveState) => void,
  ) {
    for (const [, item] of kv.list<Pending>({ prefix: PREFIX })) this.pending.set(item.run.id, item);
  }

  get empty(): boolean {
    return this.pending.size === 0;
  }

  /** 下一次該重試的真實時間。正在寫的也留一個較晚的，萬一房間在這時重啟 */
  nextAt(): number | null {
    let next: number | null = null;
    for (const item of this.pending.values()) {
      const at = this.busy.has(item.run.id) ? item.nextAt + 30_000 : item.nextAt;
      next = Math.min(next ?? at, at);
    }
    return next;
  }

  async add(run: RunRecord): Promise<void> {
    const item: Pending = { run, tries: 0, nextAt: time.now() };
    this.pending.set(run.id, item);
    this.keep(item);
    await this.attempt(item);
  }

  async retryDue(): Promise<void> {
    const due = [...this.pending.values()].filter((p) => p.nextAt <= time.now());
    await Promise.all(due.map((p) => this.attempt(p)));
  }

  private keep(item: Pending): void {
    this.kv.put(PREFIX + item.run.id, item);
  }

  private async attempt(item: Pending): Promise<void> {
    const { run } = item;
    if (this.busy.has(run.id)) return;
    this.busy.add(run.id);
    try {
      const state = await withTimeout(this.write(item), 20_000);
      this.finish(item, state);
    } catch (err) {
      item.tries++;
      const waits = SERVER.saveRetryMs;
      item.nextAt = time.now() + waits[Math.min(item.tries, waits.length) - 1]!;
      log('warn', 'run-save-failed', { level: run.level, tries: item.tries, message: errorText(err) });
      if (time.now() - run.endedAt > SERVER.saveGiveUpMs) {
        log('error', 'run-save-abandoned', { level: run.level, tries: item.tries });
        this.finish(item, 'none');
      } else this.keep(item);
    } finally {
      this.busy.delete(run.id);
    }
  }

  private async write(item: Pending): Promise<SaveState> {
    const { run } = item;
    if (run.players.some((p) => p.old === undefined)) {
      await readOldBests(this.db, run);
      this.keep(item); // 先記住舊紀錄再寫入：重試時才不會拿自己跟自己比
    }
    if (!run.players.some((p) => p.registered)) return 'none';
    this.report(run, 'saving');
    await writeRun(this.db, run);
    return 'saved';
  }

  private finish(item: Pending, state: SaveState): void {
    this.pending.delete(item.run.id);
    this.kv.delete(PREFIX + item.run.id);
    this.report(item.run, state);
  }
}
