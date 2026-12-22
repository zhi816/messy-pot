/** 伺服器唯一的時間來源。測試換掉 now 就能快轉，不必真的等 60 秒。 */
export const time = {
  now: (): number => Date.now(),
};
