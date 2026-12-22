import type { NetCondition } from '../contract.ts';

/**
 * docs/tech/NETWORK.md §11.3 的四種網路。表格的「延遲」「抖動」是往返值
 * （§1 的目標與連線燈號都以 RTT 計），NetCondition 是單程，所以各取一半；遺失率兩個方向各自套用。
 */
export const NET_PRESETS = {
  good: { delay: 15, jitter: 2.5, loss: 0, stallEvery: 0, stallFor: 0 },
  '4g': { delay: 50, jitter: 15, loss: 0.005, stallEvery: 0, stallFor: 0 },
  bad: { delay: 150, jitter: 50, loss: 0.02, stallEvery: 0, stallFor: 0 },
  awful: { delay: 300, jitter: 100, loss: 0.05, stallEvery: 30_000, stallFor: 1000 },
} as const satisfies Record<string, NetCondition>;

export type NetPreset = keyof typeof NET_PRESETS;

/** 網址帶 ?net=bad 時模擬弱網路。正式網站要另外加 ?debug=1，一般玩家不會誤觸。 */
export function netFromUrl(search: string, dev: boolean): NetCondition | null {
  const q = new URLSearchParams(search);
  if (!dev && q.get('debug') !== '1') return null;
  const name = q.get('net');
  return name !== null && Object.hasOwn(NET_PRESETS, name) ? NET_PRESETS[name as NetPreset] : null;
}
