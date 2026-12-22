/**
 * 遊戲狀態在線上的樣子：一張「實體 id → 小 JSON」的平面表。
 * 差異＝只送變動的實體，null 表示移除。新增玩法只要多一種實體，同步程式不用改。
 */
export type Json = null | boolean | number | string | Json[] | { [key: string]: Json };
export type Entities = Record<string, Json>;
/** 值為 null 代表該實體已移除 */
export type EntityPatch = Record<string, Json>;

/** 記住上次送出的內容，每次只算出變動的部分 */
export class EntityDiffer {
  private last = new Map<string, string>();

  /** 回傳與上次相比的差異；沒有變化時回傳 null */
  diff(next: Entities): EntityPatch | null {
    const patch: EntityPatch = {};
    let changed = false;
    const seen = new Map<string, string>();
    for (const [id, value] of Object.entries(next)) {
      const text = JSON.stringify(value);
      seen.set(id, text);
      if (this.last.get(id) !== text) {
        patch[id] = value;
        changed = true;
      }
    }
    for (const id of this.last.keys()) {
      if (!seen.has(id)) {
        patch[id] = null;
        changed = true;
      }
    }
    this.last = seen;
    return changed ? patch : null;
  }
}

/** 客戶端套用：full = true 時整張換掉 */
export function applyPatch(target: Map<string, Json>, patch: EntityPatch, full: boolean): void {
  if (full) target.clear();
  for (const [id, value] of Object.entries(patch)) {
    if (value === null) target.delete(id);
    else target.set(id, value);
  }
}
