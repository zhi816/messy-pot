import type { NetCondition } from '../contract.ts';
import type { NetSim } from './netsim.ts';
import type { Wire, WireFactory } from './wire.ts';

/**
 * 需要時才下載模擬器，正式玩家不會載到。
 * 載入後掛在 globalThis.__net，瀏覽器主控台與 e2e 可以呼叫 __net.cut()、__net.freeze(2000)。
 */
export function lazySim(cond: NetCondition, inner: WireFactory): WireFactory {
  let factory: WireFactory | null = null;
  const ready = import('./netsim.ts').then(({ createNetSim }) => {
    const sim = createNetSim(cond);
    (globalThis as { __net?: NetSim }).__net = sim;
    factory = sim.wrap(inner);
    return factory;
  });
  return (url, on) => {
    if (factory) return factory(url, on);
    let wire: Wire | null = null;
    let closed = false;
    ready.then(
      (make) => {
        if (!closed) wire = make(url, on);
      },
      () => {
        if (!closed) on.close();
      },
    );
    return {
      send: (data) => wire?.send(data),
      close: () => {
        closed = true;
        wire?.close();
      },
    };
  };
}
