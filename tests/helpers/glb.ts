/** 測試用：讀店面模型（meshopt＋量化）的三角面，世界座標和遊戲裡一樣 */
import { readFileSync } from 'node:fs';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

export type Vec3 = readonly [number, number, number];
export type Triangle = readonly [Vec3, Vec3, Vec3];

export async function meshTriangles(path: string, names: readonly string[]): Promise<Triangle[]> {
  await MeshoptDecoder.ready;
  const file = readFileSync(path);
  const jsonLength = file.readUInt32LE(12);
  const gltf = JSON.parse(file.subarray(20, 20 + jsonLength).toString());
  const bin = file.subarray(28 + jsonLength);
  const view = (i: number): Buffer => {
    const v = gltf.bufferViews[i];
    const packed = v.extensions?.EXT_meshopt_compression;
    if (!packed) return bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength);
    const out = new Uint8Array(packed.count * packed.byteStride);
    const from = packed.byteOffset ?? 0;
    MeshoptDecoder.decodeGltfBuffer(
      out,
      packed.count,
      packed.byteStride,
      bin.subarray(from, from + packed.byteLength),
      packed.mode,
      packed.filter,
    );
    return Buffer.from(out.buffer);
  };
  const out: Triangle[] = [];
  // 網格掛在有名字的節點底下
  const picked = gltf.nodes.flatMap((n: { name?: string; children?: number[] }) =>
    n.name !== undefined && names.includes(n.name) ? (n.children ?? []).map((i) => gltf.nodes[i]) : [],
  );
  for (const node of picked) {
    if (node.mesh === undefined) continue;
    const scale = node.scale ?? [1, 1, 1];
    const move = node.translation ?? [0, 0, 0];
    for (const primitive of gltf.meshes[node.mesh].primitives) {
      const position = gltf.accessors[primitive.attributes.POSITION];
      const index = gltf.accessors[primitive.indices];
      const points = view(position.bufferView);
      const stride = gltf.bufferViews[position.bufferView].byteStride ?? 6;
      const indices = view(index.bufferView);
      const wide = index.componentType === 5125;
      const vertex = (n: number): Vec3 => {
        const i = wide
          ? indices.readUInt32LE((index.byteOffset ?? 0) + n * 4)
          : indices.readUInt16LE((index.byteOffset ?? 0) + n * 2);
        const at = (position.byteOffset ?? 0) + i * stride;
        const of = (k: 0 | 1 | 2) => points.readUInt16LE(at + k * 2) * scale[k] + move[k];
        return [of(0), of(1), of(2)];
      };
      for (let n = 0; n + 2 < index.count; n += 3) out.push([vertex(n), vertex(n + 1), vertex(n + 2)]);
    }
  }
  return out;
}
