import { Group, PerspectiveCamera } from 'three';
import type { Chef } from '../../src/client/play/scene/chef.ts';
import type { Stage } from '../../src/client/play/scene/stage.ts';

/** 去背拍一張：hide 其他東西，照遊戲同一套燈光 */
export function shoot(stage: Stage, node: Group, w: number, h: number, camera: PerspectiveCamera): string {
  const seen = stage.scene.children.filter((c) => c instanceof Group && c !== node && c.visible);
  for (const c of seen) c.visible = false;
  const bg = stage.scene.background;
  stage.scene.background = null;
  if (node.parent !== stage.scene) stage.scene.add(node);
  stage.renderer.setPixelRatio(1);
  stage.renderer.setSize(w, h, false);
  stage.renderer.setClearColor(0x000000, 0);
  stage.renderer.render(stage.scene, camera);
  const url = stage.canvas.toDataURL('image/png');
  stage.scene.background = bg;
  for (const c of seen) c.visible = true;
  (stage as unknown as { size: object }).size = { w: 0, h: 0, dpr: 0 };
  return url;
}

export interface Shot {
  yaw?: number;
  act?: Parameters<Chef['update']>[1]['act'];
  carrying?: boolean;
  /** 看哪裡、離多遠、俯角 */
  at?: number;
  dist?: number;
  pitch?: number;
}
export function portrait(stage: Stage, chef: Chef, w: number, h: number, o: Shot = {}): string {
  for (let k = 0; k < 40; k++)
    chef.update(1 / 30, { x: 0, z: 0, yaw: o.yaw ?? 0.2, moving: false, carrying: o.carrying ?? false, act: o.act ?? null });
  const camera = new PerspectiveCamera(20, w / h, 0.1, 40);
  const [d, p, y] = [o.dist ?? 4, o.pitch ?? 0.12, o.at ?? 0.56];
  camera.position.set(0, y + d * Math.sin(p), d * Math.cos(p));
  camera.rotation.set(-p, 0, 0);
  const url = shoot(stage, chef.root as Group, w, h, camera);
  chef.root.removeFromParent();
  return url;
}
