import { type Point2, pathDistance } from '../../../shared/levels/guest-path.ts';

const EPS = 1e-6;

/** 沿折線等速插值並回傳當下座標、面朝方向與進度 0–1 */
export function guestPoseOnPath(
  path: readonly Point2[],
  k0: number,
  k1: number,
  tick: number,
): { x: number; y: number; yaw: number; progress: number } {
  if (path.length === 0) return { x: 0, y: 0, yaw: 0, progress: 1 };
  if (path.length === 1) return { x: path[0]![0], y: path[0]![1], yaw: 0, progress: 1 };
  const total = pathDistance(path);
  const progress = Math.min(1, Math.max(0, (tick - k0) / Math.max(1, k1 - k0)));
  if (total <= EPS) {
    const last = path[path.length - 1]!;
    return { x: last[0], y: last[1], yaw: 0, progress: 1 };
  }
  const target = progress * total;
  let acc = 0;
  for (let i = 1; i < path.length; i++) {
    const a = path[i - 1]!;
    const b = path[i]!;
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (acc + len >= target - EPS || i === path.length - 1) {
      const r = len > EPS ? Math.min(1, Math.max(0, (target - acc) / len)) : 1;
      const yaw = len > EPS ? Math.atan2(b[0] - a[0], b[1] - a[1]) : 0;
      return { x: a[0] + (b[0] - a[0]) * r, y: a[1] + (b[1] - a[1]) * r, yaw, progress };
    }
    acc += len;
  }
  const last = path[path.length - 1]!;
  const prev = path[path.length - 2]!;
  return { x: last[0], y: last[1], yaw: Math.atan2(last[0] - prev[0], last[1] - prev[1]), progress: 1 };
}
