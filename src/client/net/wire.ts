/**
 * WebSocket 的最小介面。只留連線層真正需要的動作，弱網路模擬器和測試用的假伺服器
 * 才能用同一個形狀包起來。
 */
export interface WireHandlers {
  open(): void;
  message(data: string): void;
  /** 對方或網路結束了連線；自己呼叫 close() 不會收到 */
  close(): void;
}

export interface Wire {
  send(data: string): void;
  close(): void;
}

export type WireFactory = (url: string, on: WireHandlers) => Wire;

export const webSocketWire: WireFactory = (url, on) => {
  const ws = new WebSocket(url);
  let ended = false;
  const end = () => {
    if (ended) return;
    ended = true;
    on.close();
  };
  ws.onopen = () => {
    if (!ended) on.open();
  };
  ws.onmessage = (e: MessageEvent<unknown>) => {
    if (!ended && typeof e.data === 'string') on.message(e.data);
  };
  ws.onclose = end;
  // 有些內建瀏覽器連不上時只觸發 error
  ws.onerror = end;
  return {
    send(data) {
      if (ws.readyState === WebSocket.OPEN) ws.send(data);
    },
    close() {
      ended = true;
      ws.close();
    },
  };
};
