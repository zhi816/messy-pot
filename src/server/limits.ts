import { SERVER } from './config.ts';
import { HttpError, isLocal } from './http.ts';
import { time } from './time.ts';

/**
 * 依來源 IP 限流，防止亂猜房號、大量登入別人的 ID。只看來源、不鎖帳號：
 * 誰亂試都不會害本人進不來。IP 只當計數的鍵，不儲存也不寫進紀錄。
 * 平台的計數是「約略」的，擋得住暴力猜測就夠了。
 */
const penalty = new Map<string, number>();
const PENALTY_MAX = 5000;

export class Limits {
  private readonly ip: string | null;

  constructor(
    private readonly env: Env,
    request: Request,
    url: URL,
  ) {
    // 本機開發與自動測試都來自同一個 IP，不限流
    this.ip = isLocal(url) ? null : request.headers.get('cf-connecting-ip');
  }

  private async spend(limiter: RateLimit | undefined): Promise<boolean> {
    if (!this.ip || !limiter) return true;
    return (await limiter.limit({ key: this.ip })).success;
  }

  /** 一般請求 */
  async api(): Promise<boolean> {
    if (this.ip) {
      const until = penalty.get(this.ip);
      if (until !== undefined && time.now() < until) return false;
      if (until !== undefined) penalty.delete(this.ip);
    }
    return this.spend(this.env.API_LIMIT);
  }

  /**
   * 連進房間。自己一份額度：朋友常共用同一個 Wi-Fi，換造型、查紀錄用掉的次數不能害人進不了房。
   * 也不看「猜錯暫停」，否則一個人打錯代碼，整間屋子的人拿著對的代碼也進不去。
   */
  join(): Promise<boolean> {
    return this.spend(this.env.JOIN_LIMIT);
  }

  /** 查到不存在的房間，或用「這是我」換成別人的登入 ID */
  async guess(): Promise<boolean> {
    const ok = await this.spend(this.env.CODE_LIMIT);
    if (!ok && this.ip) {
      // 只數失敗的次數擋不住「猜中」的那一次，所以超過後整個來源先停一分鐘
      if (penalty.size >= PENALTY_MAX) penalty.clear();
      penalty.set(this.ip, time.now() + SERVER.penaltyMs);
    }
    return ok;
  }
}

export const tooMany = () =>
  new HttpError(429, 'rate-limit', { 'retry-after': String(SERVER.penaltyMs / 1000) });
