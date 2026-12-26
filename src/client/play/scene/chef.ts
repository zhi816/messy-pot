import type { Group, Mesh } from 'three';
import type { Look } from '../../../shared/look.ts';
import { blinks } from '../model/looks.ts';
import type { Doll } from './cast.ts';
import { chefModel, LIMBS, type Limb } from './chef-model.ts';
import type { Kit } from './kit.ts';
import { disc } from './shape.ts';
import { geometryOf, type Stage } from './stage.ts';

export type Act = 'chop' | 'wash' | 'wave' | 'cheer' | null;

export interface ChefPoseIn {
  x: number;
  z: number;
  /** 面向：+z（朝鏡頭）是 0 */
  yaw: number;
  moving: boolean;
  carrying: boolean;
  act: Act;
}

const damp = (from: number, to: number, rate: number, dt: number) =>
  from + (to - from) * (1 - Math.exp(-rate * dt));

/**
 * 一個公仔廚師。模型是七塊硬零件，動作全用算的（走路左右晃、拿東西抬手、切菜、洗碗），
 * 不用骨架動畫，下載量是零。
 */
export class Chef {
  readonly root: Group;
  /** 手上的東西掛在這裡 */
  readonly hand: Group;
  private readonly bob: Group;
  private readonly joints = {} as Record<Limb, Group>;
  private readonly meshes = {} as Record<Limb, Mesh>;
  private readonly shadow: Mesh;
  private readonly rest = {} as Record<Limb, readonly [number, number, number]>;
  /** 現在是哪一個公仔；自己搭配的是 null */
  private doll: Doll | null = null;
  /** 閉著的眼睛（公仔才有）；自己搭配的是把眼睛壓扁 */
  private lids: Mesh | null = null;
  private lookKey = '';
  private blinks = false;
  private yaw = 0;
  private walk = 0;
  private carry = 0;
  private hop = 0;
  /** 踮高多少 0–1 */
  private reach = 0;
  private phase = Math.random() * 6;
  private t = Math.random() * 10;
  private blinkIn = 2 + Math.random() * 3;

  constructor(
    private readonly stage: Stage,
    private readonly kit: Kit,
    look: Look,
    /** 整個人縮成幾倍 */
    size = 1,
  ) {
    this.hand = stage.group();
    this.hand.position.set(0, 0.24, 0.27);
    this.bob = stage.group(this.hand);
    this.shadow = stage.mesh(disc(0.25, 0.006, '#000000', 0.002, 0.25, 20), stage.blob, false);
    this.root = stage.group(this.bob, this.shadow);
    this.root.scale.setScalar(size);
    this.wear(look);
  }

  wear(look: Look): void {
    const key = JSON.stringify(look);
    if (key === this.lookKey) return;
    this.lookKey = key;
    const { stage } = this;
    const doll = this.kit.cast.of(look);
    if (doll && doll === this.doll) return;
    this.doll = doll;
    this.blinks = doll ? true : blinks(look);
    const model = doll?.model ?? chefModel(this.kit, look);
    const material = doll ? stage.glaze : stage.skin;
    for (const limb of LIMBS) {
      const { shape, pivot } = model[limb];
      const old = this.meshes[limb];
      if (old) {
        old.geometry.dispose();
        old.geometry = geometryOf(shape);
        old.material = material;
      } else {
        const mesh = stage.mesh(shape, material);
        mesh.receiveShadow = false;
        this.meshes[limb] = mesh;
        this.joints[limb] = stage.group(mesh);
        // 眼睛跟著頭轉；頭排在眼睛前面
        (limb === 'eyes' ? this.joints.head : this.bob).add(this.joints[limb]);
      }
      // 每個角色的頭身高低不同，換人時關節也要跟著移
      const base = limb === 'eyes' ? model.head.pivot : [0, 0, 0];
      this.rest[limb] = [pivot[0] - base[0]!, pivot[1] - base[1]!, pivot[2] - base[2]!];
      this.joints[limb].position.set(...this.rest[limb]);
    }
    this.lids?.removeFromParent();
    this.lids?.geometry.dispose();
    this.lids = null;
    this.joints.eyes.visible = true;
    if (!doll) return;
    const { lids, head } = doll.model;
    this.lids = stage.mesh(lids.shape, material);
    this.lids.receiveShadow = false;
    this.lids.position.set(
      lids.pivot[0] - head.pivot[0],
      lids.pivot[1] - head.pivot[1],
      lids.pivot[2] - head.pivot[2],
    );
    this.lids.visible = false;
    this.joints.head.add(this.lids);
  }

  /** 開心地跳一下 */
  jump(): void {
    this.hop = 1;
  }

  update(dt: number, p: ChefPoseIn): void {
    this.t += dt;
    const { t, joints: j, rest } = this;
    this.walk = damp(this.walk, p.moving ? 1 : 0, 10, dt);
    this.carry = damp(this.carry, p.carrying ? 1 : 0, 12, dt);
    this.hop = Math.max(0, this.hop - dt * 2.4);
    const turn = Math.atan2(Math.sin(p.yaw - this.yaw), Math.cos(p.yaw - this.yaw));
    this.yaw += turn * Math.min(1, dt * 12);
    const w = this.walk;
    const idle = 1 - w;
    this.phase += dt * (6 + 5.5 * w);
    const step = Math.sin(this.phase);
    const cheer = p.act === 'cheer' ? Math.abs(Math.sin(t * 6)) * 0.12 : 0;
    const lift =
      w * Math.abs(step) * 0.045 +
      idle * Math.sin(t * 2.2) * 0.006 +
      Math.sin(this.hop * Math.PI) * 0.14 +
      cheer;

    this.root.position.set(p.x, 0, p.z);
    this.root.rotation.y = this.yaw;
    // 切菜時面向鏡頭，腳在檯面後面看不到：踮高一點，手才在檯面上
    this.reach = damp(this.reach, this.doll && p.act === 'chop' && Math.cos(this.yaw) > 0.7 ? 1 : 0, 10, dt);
    this.bob.position.y = lift + this.reach * 0.1;
    this.bob.rotation.set(w * 0.06, 0, w * step * 0.11);
    const breathe = 1 + idle * Math.sin(t * 2.2) * 0.012;
    this.bob.scale.set(1 / Math.sqrt(breathe), breathe, 1 / Math.sqrt(breathe));

    const stride = this.doll?.stride ?? 1;
    j.legL.rotation.x = w * step * 0.75 * stride;
    j.legR.rotation.x = -w * step * 0.75 * stride;
    j.legL.position.y = rest.legL[1] + w * Math.max(0, -step) * 0.03 * stride;
    j.legR.position.y = rest.legR[1] + w * Math.max(0, step) * 0.03 * stride;

    const swing = w * step * 0.7 * (1 - this.carry);
    let [left, right] = [-swing - this.carry * 1.25, swing - this.carry * 1.25];
    let spreadL = 0.12 + idle * Math.sin(t * 2.2) * 0.03 - this.carry * 0.18;
    let spreadR = -spreadL;
    if (p.act === 'chop') {
      // 新公仔手短：抬高一點才碰得到檯面
      const up = this.reach * 0.75;
      right = -1.1 - up - Math.sin(t * 22) * 0.45;
      left = -0.7 - up;
      spreadL = 0.05;
    } else if (p.act === 'wash') {
      const k = Math.sin(t * 14);
      [left, right] = [-1 - k * 0.2, -1 + k * 0.2];
      [spreadL, spreadR] = [0.1 + k * 0.15, -0.1 + k * 0.15];
    } else if (p.act === 'wave') {
      right = -2.6 + Math.sin(t * 12) * 0.25;
      spreadR = -0.4;
    } else if (p.act === 'cheer') {
      left = right = -2.7;
      [spreadL, spreadR] = [0.35, -0.35];
    }
    j.armL.rotation.set(left, 0, spreadL);
    j.armR.rotation.set(right, 0, spreadR);
    const busy = p.act === 'chop' || p.act === 'wash';
    // 頭稍微抬起來，從上面看也看得到臉
    j.head.rotation.set(
      (busy ? 0.12 : -(this.doll?.lift ?? 0.12)) + idle * Math.sin(t * 0.9) * 0.03,
      idle * Math.sin(t * 0.7) * 0.12,
      -this.bob.rotation.z * 0.6 + idle * Math.sin(t * 1.3) * 0.05,
    );

    this.blinkIn -= dt;
    let open = 1;
    if (this.blinkIn < 0.12) open = (Math.abs(this.blinkIn - 0.06) / 0.06) * 0.9 + 0.1;
    if (this.blinkIn <= 0) this.blinkIn = 2 + Math.random() * 3.5;
    j.eyes.scale.y = this.blinks ? Math.min(1, open) : 1;
    if (this.lids) {
      this.lids.visible = open < 0.5;
      j.eyes.visible = !this.lids.visible;
    }
    const small = 1 - lift * 1.6;
    this.shadow.scale.set(small, 1, small * 0.9);
  }

  dispose(): void {
    this.root.removeFromParent();
    for (const limb of LIMBS) this.meshes[limb].geometry.dispose();
    this.lids?.geometry.dispose();
    this.shadow.geometry.dispose();
  }
}
