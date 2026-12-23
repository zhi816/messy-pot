import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DirectionalLight,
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
  SRGBColorSpace,
  WebGLRenderer,
} from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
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
  g.setIndex(new BufferAttribute(shape.i, 1));
  return g;
}

export class Stage {
  readonly renderer: WebGLRenderer;
  readonly scene = new Scene();
  readonly toy = new MeshStandardMaterial({ vertexColors: true, roughness: 0.62, metalness: 0 });
  readonly skin = new MeshStandardMaterial({ vertexColors: true, roughness: 0.4, metalness: 0 });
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
    camera.fov = FOV;
    camera.aspect = v.width / v.height;
    camera.position.set(v.eye.x, v.eye.y, v.eye.z);
    camera.rotation.set(-v.pitch, 0, 0);
    // 平移畫面而不是移動鏡頭，廚房的透視才不會歪
    camera.setViewOffset(v.width, v.height, -v.shift.x, -v.shift.y, v.width, v.height);
    camera.updateProjectionMatrix();
  }

  render(): void {
    if (!this.view) return;
    // 拍過小圖之後要把畫布大小換回來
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

  /**
   * 把一個模型拍成去背的小圖，訂單、食譜和計分用。只在換關卡時拍，
   * 用同一套燈光，圖示和場景裡看到的才是同一樣東西。
   */
  photo({ shape, pitch = 0.72, frame, skin, scene }: Shot, size: number): Picture {
    // 大廳的地毯是單獨一塊網格，不藏起來會拍進背景
    const seen = this.scene.children.filter((c) => (c instanceof Group || c instanceof Mesh) && c.visible);
    for (const c of seen) c.visible = false;
    const { background } = this.scene;
    this.scene.background = null;
    const mesh = this.mesh(shape, skin ? this.skin : this.toy, scene !== undefined);
    this.scene.add(mesh);

    const camera = scene ? this.wide(scene) : this.close(shape, pitch, frame);
    const [w, h] = scene ? [Math.round(size * scene.ratio), size] : [size, size];
    this.renderer.setPixelRatio(1);
    this.renderer.setSize(w, h, false);
    this.renderer.setClearColor(0x000000, 0);
    this.renderer.render(this.scene, camera);
    const picture = this.develop(w, h, !frame && !scene);

    this.scene.remove(mesh);
    mesh.geometry.dispose();
    this.scene.background = background;
    for (const c of seen) c.visible = true;
    this.size = { w: 0, h: 0, dpr: 0 };
    return picture;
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

  /** 四周的空白裁掉，瘦長的東西（麵條、蔥）縮小了才看得清楚 */
  private develop(width: number, height: number, trim: boolean): Picture {
    const paper = document.createElement('canvas');
    paper.width = width;
    paper.height = height;
    const c = paper.getContext('2d', { willReadFrequently: true })!;
    c.drawImage(this.canvas, 0, 0);
    const whole = () => ({ url: paper.toDataURL('image/png'), ratio: width / height });
    if (!trim) return whole();
    const { data } = c.getImageData(0, 0, width, height);
    let [l, t, r, b] = [width, height, -1, -1];
    for (let y = 0; y < height; y++)
      for (let x = 0; x < width; x++) {
        if (data[(y * width + x) * 4 + 3]! <= 10) continue;
        l = Math.min(l, x);
        r = Math.max(r, x);
        t = Math.min(t, y);
        b = Math.max(b, y);
      }
    if (r < 0) return whole();
    const [w, h] = [r - l + 1, b - t + 1];
    const cut = c.getImageData(l, t, w, h);
    paper.width = w;
    paper.height = h;
    c.putImageData(cut, 0, 0);
    return { url: paper.toDataURL('image/png'), ratio: w / h };
  }
}
