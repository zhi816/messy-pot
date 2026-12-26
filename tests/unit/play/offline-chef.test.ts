import { readFileSync } from 'node:fs';
import { type Mesh, MeshBasicMaterial, type MeshStandardMaterial } from 'three';
import { describe, expect, it } from 'vitest';
import { Chef } from '../../../src/client/play/scene/chef.ts';
import { LIMBS } from '../../../src/client/play/scene/chef-model.ts';
import type { Kit } from '../../../src/client/play/scene/kit.ts';
import { disc } from '../../../src/client/play/scene/shape.ts';
import { ghosted, Stage } from '../../../src/client/play/scene/stage.ts';

const source = (path: string) => readFileSync(new URL(`../../../src/${path}`, import.meta.url), 'utf8');

describe('斷線的角色變半透明（試玩問題 38）', () => {
  const paint = new MeshBasicMaterial();
  const stage = Object.assign(Object.create(Stage.prototype) as Stage, {
    glaze: paint,
    ghost: ghosted(),
    blob: new MeshBasicMaterial(),
  });
  const part = { shape: disc(0.1, 0.1, '#ffffff'), pivot: [0, 0, 0] as const };
  const doll = () => ({
    model: Object.fromEntries([...LIMBS, 'lids'].map((name) => [name, part])),
    stride: 1,
  });
  const dolls = [doll(), doll()];
  const kit = { cast: { of: (look: { who: number }) => dolls[look.who % 2] } } as unknown as Kit;

  /** 身上的零件用的材質（腳下的影子不算） */
  const worn = (chef: Chef) => {
    const used = new Set<unknown>();
    chef.root.children[0]!.traverse((o) => {
      const mesh = o as Mesh;
      if (mesh.isMesh) used.add(mesh.material);
    });
    return [...used];
  };

  it('斷線整個人變半透明，換角色還是半透明，接回來變回來', () => {
    const chef = new Chef(stage, kit, { who: 0 } as never);
    expect(worn(chef)).toEqual([paint]);
    chef.fade(true);
    expect(worn(chef)).toEqual([stage.ghost]);
    chef.wear({ who: 1 } as never);
    expect(worn(chef)).toEqual([stage.ghost]);
    chef.fade(false);
    expect(worn(chef)).toEqual([paint]);
  });

  it('同一個造型有人斷線，其他人不會跟著變透明；接回來也不影響別人', () => {
    const [gone, still] = [0, 1].map(() => new Chef(stage, kit, { who: 0 } as never)) as [Chef, Chef];
    gone.fade(true);
    expect(worn(gone)).toEqual([stage.ghost]);
    expect(worn(still)).toEqual([stage.glaze]);
    // 換的是每個人自己用哪一種材質，大家共用的那一種沒有被改到
    expect(stage.ghost).not.toBe(stage.glaze);
    expect(stage.glaze.transparent).toBe(false);
    expect(stage.glaze.opacity).toBe(1);
    // 接回來的那個恢復不透明，換另一個人斷線也一樣各管各的
    gone.fade(false);
    still.fade(true);
    expect(worn(gone)).toEqual([stage.glaze]);
    expect(worn(still)).toEqual([stage.ghost]);
  });

  it('半透明的材質看得到後面，遊戲照房間裡誰在線上切換', () => {
    const ghost = ghosted() as MeshStandardMaterial;
    expect(ghost.transparent).toBe(true);
    expect(ghost.opacity).toBeLessThan(0.6);
    expect(source('client/play/scene/director.ts')).toContain('fade(!seat.on)');
  });
});
