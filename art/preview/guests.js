// Guest samples: loader, joints and poses. Not game code; imports the shared stage and colouring from chefs.js and changes nothing there.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { loadChefs, paint, toyMat, eyeMat } from './chefs.js';

const JOINTS = ['body', 'head', 'eyes', 'lids', 'armL', 'armR', 'legL', 'legR'];
const y = ([a, b, c]) => new THREE.Vector3(a, c, -b);          // the json is Z up like Blender
export async function loadGuests(url, info) {
  const [parts, meta] = await Promise.all([loadChefs(url), fetch(info).then(r => r.json())]);
  return { parts, meta: meta.guests };
}
export class Guest {
  constructor(lib, kind, palette = {}) {
    this.meta = lib.meta[kind]; const pal = { ...this.meta.palette, ...palette }, P = this.meta.pivots;
    this.root = new THREE.Group(); this.bob = new THREE.Group(); this.root.add(this.bob); this.j = {}; this.triangles = 0;
    for (const k of JOINTS) this.j[k] = new THREE.Group();
    for (const k of JOINTS) {
      const inHead = k === 'eyes' || k === 'lids', p = y(P[k]); this.j[k].position.copy(inHead ? p.sub(y(P.head)) : p); (inHead ? this.j.head : this.bob).add(this.j[k]);
      const gs = lib.parts.filter(q => q.var === kind && q.group === k).map(q => paint(q, pal, this.meta.gloss)); if (!gs.length) continue;
      const m = new THREE.Mesh(mergeGeometries(gs), k === 'eyes' || k === 'lids' ? eyeMat : toyMat); m.castShadow = true; this.j[k].add(m); if (k !== 'lids') this.triangles += m.geometry.index.count / 3;
    }
    this.rest = Object.fromEntries(JOINTS.map(k => [k, this.j[k].position.clone()])); this.blink(1); this.stand();
  }
  blink(open) { const shut = open < .5; this.j.eyes.visible = !shut; this.j.lids.visible = shut; this.j.eyes.scale.y = Math.min(1, open); }
  stand(tilt = 0) { for (const k of JOINTS) { this.j[k].position.copy(this.rest[k]); this.j[k].rotation.set(0, 0, 0); } this.bob.position.set(0, 0, 0); this.bob.rotation.set(0, 0, 0); this.j.head.rotation.x = -this.meta.lift * tilt; }
  // same walk as the players, with this guest's own step length
  walk(phase, w = 1, tilt = 1) {
    this.stand(tilt); const j = this.j, s = Math.sin(phase), L = s * .75 * this.meta.stride;
    this.bob.position.y = w * Math.abs(s) * .035; this.bob.rotation.set(w * .05, 0, w * s * .10); j.legL.rotation.x = w * L; j.legR.rotation.x = -w * L;
    j.legL.position.y += w * Math.max(0, -s) * .02; j.legR.position.y += w * Math.max(0, s) * .02; j.armL.rotation.set(-w * s * .6, 0, .08); j.armR.rotation.set(w * s * .6, 0, -.08);
  }
  // seat = height of the cushion. fwd = how far the guest sits in front of the middle of the chair. leg/arm = [turn about x, up, forward] and [turn x, y, z] from the json
  sit(tilt = 0, seat = .205) {
    this.stand(tilt); const { lift, leg, arm, fwd = 0 } = this.meta.sit; this.bob.position.set(0, lift + seat - .205, fwd);
    for (const [k, s] of [['L', 1], ['R', -1]]) { const g = this.j['leg' + k]; g.rotation.x = leg[0]; g.position.y += leg[1]; g.position.z -= leg[2]; g.rotation.y = s * (leg[3] || 0); this.j['arm' + k].rotation.set(arm[0], s * arm[1], s * arm[2]); }
  }
}
