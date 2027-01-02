import { vi } from 'vitest';

/** 剛好夠 Preact 畫畫面、點按鈕、打字用的假 DOM。不裝 jsdom，只有要測介面邏輯的幾個檔案用 */
export class Node extends EventTarget {
  childNodes: Node[] = [];
  parentNode: Node | null = null;
  namespaceURI = 'http://www.w3.org/1999/xhtml';
  attributes = [];
  /** 測試要看的：setAttribute 和 style 寫了什麼 */
  attrs: Record<string, string> = {};
  style: Record<string, unknown> & { setProperty: (name: string, value: string) => void } = {
    setProperty: (name: string, value: string) => {
      this.style[name] = value;
    },
  };
  data = '';
  value = '';
  constructor(
    readonly nodeType: number,
    readonly localName: string,
    readonly ownerDocument: FakeDocument,
  ) {
    super();
  }
  get firstChild(): Node | null {
    return this.childNodes[0] ?? null;
  }
  get nextSibling(): Node | null {
    const all = this.parentNode?.childNodes ?? [];
    return all[all.indexOf(this) + 1] ?? null;
  }
  insertBefore(child: Node, before: Node | null): Node {
    child.remove();
    const at = before ? this.childNodes.indexOf(before) : this.childNodes.length;
    this.childNodes.splice(at, 0, child);
    child.parentNode = this;
    return child;
  }
  appendChild(child: Node): Node {
    return this.insertBefore(child, null);
  }
  removeChild(child: Node): Node {
    this.childNodes = this.childNodes.filter((c) => c !== child);
    child.parentNode = null;
    return child;
  }
  remove(): void {
    this.parentNode?.removeChild(this);
  }
  setAttribute(name: string, value: unknown): void {
    this.attrs[name] = String(value);
  }
  removeAttribute(name: string): void {
    delete this.attrs[name];
  }
  querySelector(): null {
    return null;
  }
  contains(other: Node | null): boolean {
    return other !== null && (other === this || this.childNodes.some((c) => c.contains(other)));
  }
  blur(): void {
    if (this.ownerDocument.activeElement !== this) return;
    this.ownerDocument.activeElement = null;
    this.dispatchEvent(new Event('blur'));
  }

  // ───────── 測試用 ─────────
  get text(): string {
    return this.nodeType === 3 ? this.data : this.childNodes.map((c) => c.text).join('');
  }
  all(name: string): Node[] {
    return this.childNodes.flatMap((c) => [...(c.localName === name ? [c] : []), ...c.all(name)]);
  }
  click(): void {
    this.dispatchEvent(new Event('click'));
  }
  type(text: string): void {
    this.ownerDocument.activeElement = this;
    this.value = text;
    this.dispatchEvent(new Event('input'));
  }
}

export class FakeDocument extends EventTarget {
  hidden = false;
  visibilityState = 'visible';
  activeElement: Node | null = null;
  documentElement = new Node(1, 'html', this);
  createElementNS = (_: string, name: string) => new Node(1, name, this);
  createElement = (name: string) => new Node(1, name, this);
  createTextNode = (data: string) => Object.assign(new Node(3, '#text', this), { data });
}

export function fakeDom(): { document: FakeDocument; root: Node } {
  const document = new FakeDocument();
  vi.stubGlobal('document', document);
  vi.stubGlobal('navigator', {});
  vi.stubGlobal('matchMedia', () => ({ matches: false }));
  vi.stubGlobal('window', globalThis);
  return { document, root: document.createElement('div') };
}

/** 等 Preact 重畫、跑完 effect */
export const paint = (ms = 60) => new Promise((done) => setTimeout(done, ms));
