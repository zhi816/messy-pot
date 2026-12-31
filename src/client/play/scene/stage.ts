import {
  AdditiveBlending,
  BufferAttribute,
  BufferGeometry,
  Color,
  DirectionalLight,
  DoubleSide,
  Group,
  HemisphereLight,
  type Material,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  NeutralToneMapping,
  PCFShadowMap,
  PerspectiveCamera,
  PMREMGenerator,
  Scene,
  ShaderMaterial,
  SRGBColorSpace,
  Vector4,
  WebGLRenderer,
} from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import type { Box } from '../model/bubbles.ts';
import { FOV, type View } from '../model/view.ts';
import type { Shot } from './pictures.ts';
import type { Shape } from './shape.ts';

/**
 * 3D 舞台：畫布、燈光、鏡頭。燈光與材質照 docs/art/ART_BIBLE.md 的公仔質感。
 * 整個遊戲只有一個，首頁、大廳、廚房輪流使用，手機上才不會重複佔用顯示記憶體。
 */

/** 再高看不出差別，只會讓手機發燙 */
const MAX_DPR = 1.75;
/** 結算背景那張小圖多寬 */
const VIEW_WIDTH = 72;

/** 拍好的小圖；ratio 是寬除以高 */
export interface Picture {
  url: string;
  ratio: number;
}

export function geometryOf(shape: Shape): BufferGeometry {
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(shape.p, 3));
  g.setAttribute('normal', new BufferAttribute(shape.n, 3));
  g.setAttribute('color', new BufferAttribute(shape.c, 3));
  if (shape.g) g.setAttribute('gloss', new BufferAttribute(shape.g, 1));
  g.setIndex(new BufferAttribute(shape.i, 1));
  return g;
}

/** 同一塊模型上有霧面也有亮面：每個頂點的 gloss 越高越亮；沒有這個數字的模型就是霧面 */
function glazed(): MeshStandardMaterial {
  const m = new MeshStandardMaterial({ vertexColors: true, roughness: 0.64, metalness: 0 });
  // 薄的招牌、葉子只有一面，兩面都投影才不會漏光
  m.shadowSide = DoubleSide;
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float gloss;\nvarying float vGloss;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGloss = gloss;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vGloss;')
      .replace(
        '#include <roughnessmap_fragment>',
        '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.16, vGloss);',
      );
  };
  return m;
}

/** 斷線的角色：和平常同一種材質，半透明（NETWORK.md §8.2） */
export function ghosted(): MeshStandardMaterial {
  const m = glazed();
  m.transparent = true;
  m.opacity = 0.4;
  return m;
}

export class Stage {
  readonly renderer: WebGLRenderer;
  readonly scene = new Scene();
  readonly toy = new MeshStandardMaterial({ vertexColors: true, roughness: 0.62, metalness: 0 });
  readonly skin = new MeshStandardMaterial({ vertexColors: true, roughness: 0.4, metalness: 0 });
  /** 新一套模型（店面、公仔、桌椅、食物） */
  readonly glaze = glazed();
  readonly ghost = ghosted();
  /** 玻璃：很薄的一層反光 */
  readonly glass = new MeshStandardMaterial({
    vertexColors: true,
    roughness: 0.12,
    transparent: true,
    opacity: 0.2,
    depthWrite: false,
  });
  /** 牆腳和櫃子腳的柔和暗影：顏色的第一個數字是淡掉多少 */
  readonly shade = new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    vertexShader:
      'attribute vec3 color; varying float a; void main() { a = 1. - color.r; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'varying float a; void main() { gl_FragColor = vec4(.34, .20, .13, a * a * .34); }',
  });
  /** 門開著時看到的外面：不受光 */
  readonly outside = new MeshBasicMaterial({ vertexColors: true });
  /** 門口灑進來的光：加亮底下的顏色，黑的地方就是沒有光 */
  readonly shine = new MeshBasicMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0.55,
    blending: AdditiveBlending,
    depthWrite: false,
  });
  /** 不受光的標記：落點、亮框 */
  readonly glow = new MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.9 });
  /** 角色腳下的柔和暗影 */
  readonly blob = new MeshBasicMaterial({
    color: 0x3a2418,
    transparent: true,
    opacity: 0.2,
    depthWrite: false,
  });
  private readonly camera = new PerspectiveCamera(FOV, 1, 0.5, 80);
  private readonly sun = new DirectionalLight('#fff0dc', 1.75);
  private readonly sky = new HemisphereLight('#fff4e6', '#e2c09a', 0.85);
  private size = { w: 0, h: 0, dpr: 0 };
  private view: View | null = null;
  private radius = 5;

  constructor(readonly canvas: HTMLCanvasElement) {
    this.renderer = new WebGLRenderer({
      canvas,
      alpha: true,
      antialias: true,
      powerPreference: 'high-performance',
    });
    this.renderer.outputColorSpace = SRGBColorSpace;
    this.renderer.toneMapping = NeutralToneMapping;
    this.renderer.toneMappingExposure = 1.02;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    this.lightUp();
    // 手機切到別的 app 時可能把顯示記憶體收走；環境光是算出來的貼圖，要重算一次，不然整個變暗
    canvas.addEventListener('webglcontextrestored', () => this.lightUp());

    this.sun.position.set(-3.2, 7.5, 4.6);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(1024, 1024);
    this.sun.shadow.bias = -0.0008;
    this.sun.shadow.normalBias = 0.025;
    this.sun.shadow.radius = 4;
    this.scene.add(this.sun, this.sky);
    this.mood('#f3e3cf', '#fff0dc');
  }

  private lightUp(): void {
    this.scene.environment?.dispose();
    const pmrem = new PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.55;
    pmrem.dispose();
  }

  /** bg 是 null 就透明，露出畫布的 CSS 背景 */
  mood(bg: string | null, light: string): void {
    this.scene.background = bg === null ? null : new Color(bg);
    this.sun.color.set(light);
  }

  mesh(shape: Shape, material: Material = this.toy, shadow = true): Mesh {
    const m = new Mesh(geometryOf(shape), material);
    m.castShadow = shadow;
    m.receiveShadow = shadow;
    return m;
  }

  group(...children: (Group | Mesh)[]): Group {
    const g = new Group();
    if (children.length > 0) g.add(...children);
    return g;
  }

  /** radius：影子要涵蓋多大的範圍（公尺） */
  look(view: View, radius: number): void {
    const dpr = Math.min(MAX_DPR, window.devicePixelRatio || 1);
    const { width: w, height: h } = view;
    if (this.size.w !== w || this.size.h !== h || this.size.dpr !== dpr) {
      this.size = { w, h, dpr };
      this.renderer.setPixelRatio(dpr);
      this.renderer.setSize(w, h, false);
    }
    this.view = view;
    this.radius = radius;
    this.aim(this.camera, view);
    const box = this.sun.shadow.camera;
    if (box.right !== radius) {
      box.left = box.bottom = -radius;
      box.right = box.top = radius;
      box.near = 0.5;
      box.far = 22;
      box.updateProjectionMatrix();
    }
  }

  private aim(camera: PerspectiveCamera, v: View): void {
    // 視角從焦距算回來：2-1 用自己的鏡頭（view.ts 的 LEVEL_LOOK）
    camera.fov = (Math.atan(v.height / 2 / v.focal) * 360) / Math.PI;
    camera.aspect = v.width / v.height;
    camera.position.set(v.eye.x, v.eye.y, v.eye.z);
    camera.rotation.set(-v.pitch, 0, 0);
    // 平移畫面而不是移動鏡頭，廚房的透視才不會歪
    camera.setViewOffset(v.width, v.height, -v.shift.x, -v.shift.y, v.width, v.height);
    camera.updateProjectionMatrix();
  }

  render(): void {
    if (!this.view) return;
    // 為了拍小圖放大過畫布的話，換回來
    if (this.size.w === 0) this.look(this.view, this.radius);
    this.renderer.render(this.scene, this.camera);
  }

  /**
   * 把現在的畫面縮成很小一張，放進畫布的 CSS 變數 --view；放大後自然是模糊的背景。
   * 一次縮一半，直接縮到最小會有鋸齒
   */
  keepView(): void {
    this.render();
    let from: HTMLCanvasElement = this.canvas;
    while (from.width > VIEW_WIDTH) {
      const half = document.createElement('canvas');
      half.width = Math.max(VIEW_WIDTH, Math.round(from.width / 2));
      half.height = Math.max(1, Math.round((from.height * half.width) / from.width));
      half.getContext('2d')?.drawImage(from, 0, 0, half.width, half.height);
      from = half;
    }
    this.canvas.style.setProperty('--view', `url(${from.toDataURL('image/png')})`);
  }

  /** 畫布的實際大小（px）。小於這個大小就先放大，下一次 render 會換回來 */
  room(w: number, h: number): { w: number; h: number } {
    if (this.canvas.width < w || this.canvas.height < h) {
      this.renderer.setPixelRatio(1);
      this.renderer.setSize(Math.max(w, this.canvas.width), Math.max(h, this.canvas.height), false);
      this.size = { w: 0, h: 0, dpr: 0 };
    }
    return { w: this.canvas.width, h: this.canvas.height };
  }

  /**
   * 把模型拍成去背的小圖，訂單、食譜和計分用。用同一套燈光，圖示和場景裡看到的才是同一樣東西。
   * 幾張一起排在遊戲的畫布上，一次讀回來，接著的 render 會蓋掉。不能每張都改畫布大小：
   * 那要等顯示晶片把手上的事做完，慢的手機會卡住好幾秒
   */
  photos(jobs: Iterable<{ shot: Shot; box: Box }>): Picture[] {
    const { renderer, scene } = this;
    // 大廳的地毯是單獨一塊網格，不藏起來會拍進背景
    const seen = scene.children.filter((c) => (c instanceof Group || c instanceof Mesh) && c.visible);
    for (const c of seen) c.visible = false;
    const { background } = scene;
    scene.background = null;
    renderer.setClearColor(0x000000, 0);
    const [view, dpr, tall] = [
      renderer.getViewport(new Vector4()),
      renderer.getPixelRatio(),
      this.canvas.height,
    ];
    renderer.setScissorTest(true);

    const done: { box: Box; trim: boolean }[] = [];
    for (const { shot, box } of jobs) {
      const { shape, pitch = 0.72, frame, material, scene: wide } = shot;
      const mesh = this.mesh(shape, material ? this[material] : this.toy, wide !== undefined);
      scene.add(mesh);
      // WebGL 的 y 從下面算起
      const at = [box.x / dpr, (tall - box.y - box.h) / dpr, box.w / dpr, box.h / dpr] as const;
      renderer.setViewport(...at);
      renderer.setScissor(...at);
      renderer.render(scene, wide ? this.wide(wide) : this.close(shape, pitch, frame));
      scene.remove(mesh);
      mesh.geometry.dispose();
      done.push({ box, trim: !frame && !wide });
    }

    renderer.setScissorTest(false);
    renderer.setViewport(view);
    scene.background = background;
    for (const c of seen) c.visible = true;
    return this.develop(done);
  }

  private wide({ eye, at, ratio }: NonNullable<Shot['scene']>): PerspectiveCamera {
    const camera = new PerspectiveCamera(24, ratio, 0.1, 40);
    camera.position.set(...eye);
    camera.lookAt(...at);
    return camera;
  }
  /** 鏡頭退到剛好拍得下整個東西 */
  private close(shape: Shape, pitch: number, frame: Shot['frame']): PerspectiveCamera {
    let [r, lo, hi] = [0.01, 9, -9];
    for (let k = 0; k < shape.p.length; k += 3) {
      r = Math.max(r, Math.hypot(shape.p[k]!, shape.p[k + 2]!));
      lo = Math.min(lo, shape.p[k + 1]!);
      hi = Math.max(hi, shape.p[k + 1]!);
    }
    const reach = frame?.r ?? Math.max(r, (hi - lo) * 0.62) * 1.04;
    const dist = reach / Math.tan((FOV * Math.PI) / 360) / Math.cos(0.1);
    const mid = frame?.y ?? (lo + hi) / 2;
    const camera = new PerspectiveCamera(FOV, 1, 0.05, 20);
    camera.position.set(0, mid + dist * Math.sin(pitch), dist * Math.cos(pitch));
    camera.rotation.set(-pitch, 0, 0);
    return camera;
  }

  /** 一次讀回來再分開。trim：四周的空白裁掉，瘦長的東西（麵條、蔥）縮小了才看得清楚 */
  private develop(done: readonly { box: Box; trim: boolean }[]): Picture[] {
    if (done.length === 0) return [];
    const [width, height] = [
      Math.max(...done.map(({ box }) => box.x + box.w)),
      Math.max(...done.map(({ box }) => box.y + box.h)),
    ];
    const sheet = document.createElement('canvas');
    sheet.width = width;
    sheet.height = height;
    const all = sheet.getContext('2d', { willReadFrequently: true })!;
    all.drawImage(this.canvas, 0, 0);
    return done.map(({ box, trim }) => {
      const whole = all.getImageData(box.x, box.y, box.w, box.h);
      const { x, y, w, h } = (trim && inked(whole)) || { x: 0, y: 0, w: box.w, h: box.h };
      const paper = document.createElement('canvas');
      paper.width = w;
      paper.height = h;
      paper.getContext('2d')!.putImageData(whole, -x, -y);
      return { url: paper.toDataURL('image/png'), ratio: w / h };
    });
  }
}

/** 有東西的範圍；整張都空白就是 null */
function inked({ data, width, height }: ImageData): Box | null {
  let [l, t, r, b] = [width, height, -1, -1];
  for (let y = 0; y < height; y++)
    for (let x = 0; x < width; x++) {
      if (data[(y * width + x) * 4 + 3]! <= 10) continue;
      l = Math.min(l, x);
      r = Math.max(r, x);
      t = Math.min(t, y);
      b = Math.max(b, y);
    }
  return r < 0 ? null : { x: l, y: t, w: r - l + 1, h: b - t + 1 };
}
