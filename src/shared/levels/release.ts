/**
 * 測試版先開哪些關（ADR-0048）。名單只放在這裡，伺服器和選關畫面都看這一份。
 * - 做好一關：從 `soon` 拿掉它的編號，重新部署
 * - 正式版要一關一關解鎖：`openAll` 改成 false，規則是 index.ts 的 `isUnlocked`
 */
export interface Release {
  /** true = 沒鎖住的關卡一開始就全部能選 */
  openAll: boolean;
  /** 還沒做完的關卡：選關畫面顯示「即將開放」，伺服器也不讓人選或開始 */
  soon: readonly string[];
}

/** 只有瀏覽器實測會給值（tests/e2e/serve.mjs），讓鎖住的關卡照樣測得到。平常和正式部署都沒有 */
declare const __SOON_LEVELS__: readonly string[] | undefined;

export const RELEASE: Release = {
  openAll: true,
  soon:
    typeof __SOON_LEVELS__ === 'undefined'
      ? [
          '1-1',
          '1-2',
          '1-3',
          '1-4',
          '1-5',
          '1-6',
          '2-1',
          '2-2',
          '2-3',
          '2-4',
          '2-5',
          '2-6',
          '3-1',
          '3-2',
          '3-3',
          '3-4',
          '3-5',
          '3-6',
          '4-4',
          '4-5',
          '4-6',
          '5-3',
          '5-4',
          '5-5',
          '5-6',
        ]
      : __SOON_LEVELS__,
};

export const isSoon = (id: string): boolean => RELEASE.soon.includes(id);
