import {
  type BufferAttribute,
  type InterleavedBufferAttribute,
  Matrix3,
  type Matrix4,
  Mesh,
  type Object3D,
  Vector3,
} from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import dolls from '../../../../assets/glb/characters/dolls.json' with { type: 'json' };
import dollsUrl from '../../../../assets/glb/characters/dolls-lite.glb?url';
import foods from '../../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import foodsUrl from '../../../../assets/glb/ingredients/foods-lite.glb?url';
import oldGuestsUrl from '../../../../assets/glb/guests/old-guests.glb?url';
import itemsUrl from '../../../../assets/glb/ingredients/items.glb?url';
import kitchenUrl from '../../../../assets/glb/kitchen/kitchen-kit-lite.glb?url';
import manifest from '../../../../assets/glb/manifest.json' with { type: 'json' };
import { Cast, type DollBook } from './cast.ts';
import { fixFace } from './face-lines.ts';
import { type FoodBook, Kit, type Manifest, type Part } from './kit.ts';

type Attribute = BufferAttribute | InterleavedBufferAttribute;

/** 檔案裡的數字是壓縮過的整數；換回公尺，之後才能合併成一塊 */
function vectors(attribute: Attribute, change: (v: Vector3) => Vector3): Float32Array {
  const out = new Float32Array(attribute.count * 3);
  const v = new Vector3();
  for (let i = 0; i < attribute.count; i++) {
    change(v.fromBufferAttribute(attribute, i)).toArray(out, i * 3);
  }
  return out;
}

function tags(attribute: Attribute | undefined): Float32Array | undefined {
  if (!attribute) return undefined;
  const out = new Float32Array(attribute.count * 4);
  for (let i = 0; i < attribute.count; i++) {
    out[i * 4] = attribute.getX(i);
    out[i * 4 + 1] = attribute.getY(i);
    out[i * 4 + 2] = attribute.getZ(i);
  }
  return out;
}

/** 每個帶資料的節點是一個零件，底下掛一個網格；網格自己的縮放是解壓縮用的 */
export function partsOf(scene: Object3D): Part[] {
  const parts: Part[] = [];
  scene.traverse((node) => {
    if (node instanceof Mesh || Object.keys(node.userData).length === 0) return;
    const mesh = node.children.find((c) => c instanceof Mesh);
    if (!(mesh instanceof Mesh)) return;
    mesh.updateMatrix();
    const move: Matrix4 = mesh.matrix;
    const turn = new Matrix3().getNormalMatrix(move);
    const { attributes, index } = mesh.geometry;
    parts.push({
      name: String(node.userData.name ?? node.name),
      p: vectors(attributes.position, (v) => v.applyMatrix4(move)),
      n: vectors(attributes.normal, (v) => v.applyMatrix3(turn).normalize()),
      i: Uint32Array.from(index?.array ?? []),
      tag: tags(attributes.color),
      extras: node.userData as Record<string, string>,
      pivot: [node.position.x, node.position.y, node.position.z],
    });
    mesh.geometry.dispose();
  });
  return parts;
}

export async function readParts(
  url: string,
  loader: GLTFLoader,
  step: (part: number) => void = () => {},
): Promise<Part[]> {
  const { scene } = await loader.loadAsync(url, (e) => {
    if (e.lengthComputable) step(e.loaded / e.total);
  });
  step(1);
  return partsOf(scene);
}

export const glbLoader = () => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);

/** progress：載了多少，0–1 */
export async function loadKit(progress: (part: number) => void = () => {}): Promise<Kit> {
  const parts = [0, 0, 0, 0, 0];
  const loader = glbLoader();
  const [kitchen, items, guests, food, doll] = await Promise.all(
    [kitchenUrl, itemsUrl, oldGuestsUrl, foodsUrl, dollsUrl].map((url, i, all) =>
      readParts(url, loader, (part) => {
        parts[i] = part;
        progress(parts.reduce((sum, n) => sum + n, 0) / all.length);
      }),
    ),
  );
  return new Kit([
    kitchen!,
    items!,
    guests!.map(fixFace),
    manifest as unknown as Manifest,
    { parts: food!, book: foods as unknown as FoodBook },
    new Cast({ parts: doll!, book: dolls as unknown as DollBook }),
  ]);
}
