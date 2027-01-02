# 載入大小與 4 人忙碌局順暢度實測報告（W11）

> 摘要：本報告由 `[Antigravity]` 於 2026-12-23 量測（基準 `mac/browser-test` @ `1c7936c`），檢查首次載入大小對照 5 MB 上限，並於真實 Chrome 啟動 4 人忙碌局（`1-6 巷口辦桌`），在 `667×375` 與 `852×393` 兩種手機橫向尺寸搭配 CPU 1×／4×／6× 降速量測 FPS、draw calls、三角面數與卡頓尖峰。
> **未修改任何程式碼**，只新增本報告。

## 1. 測試環境與方法

- **機器**：Apple M1、Metal 3 GPU、macOS 15.6.1、Node `v24.9.0`、Google Chrome `159.0.8154.113`
- **測試設定**：Playwright 啟動乾淨 Chrome、`deviceScaleFactor: 2`、`isMobile: true`、`hasTouch: true`、`--enable-gpu --mute-audio`，連到本機正式建置 `tests/e2e/serve.mjs`（連接埠 `8796`，跑前確認無其他 Playwright／Wrangler／Workerd 行程）。
- **受測關卡**：`1-6 巷口辦桌`（4 人局）。此關為目前最大 `13×8` 地圖，包含桌邊服務、洗盤、著火、指名結帳、2 波人潮與半場加開 3 桌，負載最重。
- **量測項目**：透過頁面 `addInitScript` 唯讀攔截 `requestAnimationFrame`、`PerformanceObserver('longtask')`、WebGL `drawElements`／`drawArrays`（含 instanced）與 `HTMLCanvasElement.prototype.toDataURL`。
  - 冷啟動：`667×375`，乾淨 context，CPU 1× 與 4×。
  - 忙碌實玩：`667×375` 與 `852×393`，各測 CPU 1×（基線）、4×（中階手機）、6×（低階壓力），僅對受測主分頁開啟 CDP `Emulation.setCPUThrottlingRate`，量測「進入廚房」階段與「正式忙碌實玩」45 秒。
- **環境限制（誠實說明）**：本機是桌面 Apple M1 GPU，CDP CPU 降速能反映主執行緒 JS、GLTF 解析、陰影貼圖與 WebGL 提交負擔，且 4 人測試需在同機同時開 4 個 Chrome 分頁，**無法取代真實手機的行動 GPU 填充率、記憶體頻寬、發熱降頻與行動網路延遲實測**（見 [HANDOFF.md](../HANDOFF.md) §5）。

---

## 2. 首次載入大小與 5 MB 上限對照

### 2.1 總量對照（`dist/client/` 正式建置）

| 項目 | 原始大小 (raw) | gzip | brotli | 佔 3 MB 目標 | 佔 5 MB 上限 |
|---|---:|---:|---:|---:|---:|
| **全部建置檔合計（最壞情況首次載入）** | **1,497.0 KB** | **596.7 KB** | **533.3 KB** | **19.4%** | **11.7%** |
| 剩餘可用空間（gzip） | — | **2,475.3 KB**（至 3 MB） | — | — | **4,523.3 KB**（至 5 MB） |

> 註：目前距離 `ADR-0007` 的 **5 MB 上限**（5,120 KB）還有非常充裕的空間（**4.42 MB**）。`netsim-*.js` 僅在網址帶 `?net=` 時動態載入，`index.html` 與 `play.html` 實際只會載入其中一份。

### 2.2 全部建置檔案大小排名（目前共 8 個檔）

| 排名 | 檔案 | raw | gzip | brotli | 佔總 gzip | 備註 |
|---:|---|---:|---:|---:|---:|---|
| 1 | `assets/play-Mj8VLgFT.js` | 859.8 KB | **236.8 KB** | 196.9 KB | **39.7%** | 主程式（見 §2.3 拆解） |
| 2 | `assets/chef-DUjKP_9a.glb` | 315.6 KB | **201.6 KB** | 189.7 KB | **33.8%** | 角色模型包（合乎 ASSETS.md ≤ 300 KB 壓縮目標） |
| 3 | `assets/kitchen-kit-ltpvvcG2.glb` | 218.2 KB | **114.4 KB** | 106.2 KB | **19.2%** | 廚房設備模型包 |
| 4 | `assets/items-Cm1x73k8.glb` | 80.1 KB | **36.9 KB** | 34.5 KB | **6.2%** | 食材與道具模型包 |
| 5 | `assets/play-DW3f15NK.css` | 19.9 KB | **5.2 KB** | 4.6 KB | **0.9%** | 樣式表 |
| 6 | `assets/netsim-CEOsS3gi.js` | 1.4 KB | **0.8 KB** | 0.7 KB | **0.1%** | 弱網路模擬器（按需載入） |
| 7 | `index.html` | 1.0 KB | **0.5 KB** | 0.3 KB | **0.1%** | 入口頁 |
| 8 | `play.html` | 1.0 KB | **0.5 KB** | 0.3 KB | **0.1%** | 遊戲頁 |

### 2.3 補充：`play-*.js` 內部最大的 10 個來源模組（未壓縮原始碼佔比）

正式建置共 8 個檔案，因此額外以暫存 sourcemap（量完即刪，未留在 repo）拆解最大檔案 `play-*.js` 內部來源佔比：

| 排名 | 來源模組 | 原始大小 | 佔 `play-*.js` |
|---:|---|---:|---:|
| 1 | `node_modules/three/build/three.core.js` | 1,465.8 KB | 54.6% |
| 2 | `node_modules/three/build/three.module.js` | 659.2 KB | 24.5% |
| 3 | `node_modules/three/examples/jsm/loaders/GLTFLoader.js` | 117.1 KB | 4.4% |
| 4 | `node_modules/three/examples/jsm/utils/BufferGeometryUtils.js` | 40.5 KB | 1.5% |
| 5 | `node_modules/three/examples/jsm/libs/meshopt_decoder.module.js` | 28.3 KB | 1.1% |
| 6 | `src/client/net/session.ts` | 19.9 KB | 0.7% |
| 7 | `src/client/play/scene/food.ts` | 15.9 KB | 0.6% |
| 8 | `src/client/play/scene/play-view.ts` | 14.9 KB | 0.6% |
| 9 | `src/client/play/scene/overlay.ts` | 13.9 KB | 0.5% |
| 10 | `src/client/play/model/hud.ts` | 12.3 KB | 0.5% |

- 群組佔比：**Three.js 核心 79.1% ＋ `three/addons` 7.5% = 86.6%**；自家程式碼全部（`scene`、`net`、`shared`、`ui`、`audio`）合計僅約 **12.3%**，Preact + signals 僅 **1.1%**。

---

## 3. 冷啟動與 4 人忙碌局（`1-6`）順暢度實測

### 3.1 冷啟動（`667×375`，乾淨 context）

| CPU 降速 | 首頁可互動 (`homeReady`) | `domInteractive` | `first-paint` | `FCP` | Long Task 數 | 最長 Long Task |
|---|---:|---:|---:|---:|---:|---:|
| **1×** | 250 ms | 25 ms | 52 ms | 180 ms | 1 | **78 ms** |
| **4×** | 547 ms | 29 ms | 56 ms | 320 ms | 2 | **232 ms**（另有 94 ms） |

- 本機伺服器載入 3 個 GLB 合計僅耗時約 7–10 ms（正式環境會加上行動網路 RTT 與下載時間）。

### 3.2 進入廚房（`enter-kitchen` 階段：按開始到進入 `1-6` 首數秒）

| 視窗尺寸 | CPU | 平均 FPS | 最大單幀 (`max`) | Long Task 數 | 最長 Long Task | `toDataURL` 次數／總耗時／最長 |
|---|---|---:|---:|---:|---:|---|
| 667×375 | 1× | 52.6 | **166.7 ms** | 2 | 99 ms | 6 次 / 11.4 ms / 2.3 ms |
| 667×375 | 4× | 51.9 | **249.9 ms** | 2 | **251 ms** | 6 次 / 17.7 ms / 3.9 ms |
| 667×375 | 6× | 47.9 | **450.0 ms** | 2 | **433 ms** | 6 次 / 21.1 ms / 4.7 ms |
| 852×393 | 1× | 52.6 | **183.3 ms** | 7 | 89 ms | 6 次 / 14.0 ms / 3.0 ms |
| 852×393 | 4× | 51.1 | **283.3 ms** | 2 | **273 ms** | 6 次 / 22.7 ms / 6.3 ms |
| 852×393 | 6× | 47.1 | **466.7 ms** | 2 | **437 ms** | 6 次 / 15.9 ms / 3.2 ms |

### 3.3 忙碌實玩 45 秒（`playing-busy`，4 人同時做菜）

| 視窗尺寸 | CPU | 平均 FPS | 1% Low FPS | p50 | p95 | max | >33.3 ms | >50 ms | >100 ms 幀數 | Draw Calls (均／最高) | 三角面數 (均／最高) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 667×375 | 1× | 56.3 | **9.5** | 16.7 ms | 16.8 ms | **183.3 ms** | 1.49% | 1.30% | 15 | **100.5** / **109** | **468,452** / **496,772** |
| 667×375 | 4× | 57.4 | 16.7 | 16.7 ms | 16.8 ms | 100.1 ms | 1.84% | 0.46% | 1 | 98.2 / **106** | **467,123** / **493,532** |
| 667×375 | 6× | 57.7 | 13.8 | 16.7 ms | 16.8 ms | 116.6 ms | 1.26% | 0.88% | 1 | 98.2 / **106** | **467,431** / **493,532** |
| 852×393 | 1× | 56.4 | **8.3** | 16.7 ms | 16.8 ms | **233.3 ms** | 0.90% | 0.74% | 15 | 99.1 / **111** | **464,798** / **493,812** |
| 852×393 | 4× | 57.3 | **11.4** | 16.7 ms | 16.8 ms | **133.4 ms** | 1.15% | 0.81% | 7 | 98.8 / **109** | **467,995** / **512,032** |
| 852×393 | 6× | 57.4 | **11.2** | 16.7 ms | 16.8 ms | **150.0 ms** | 0.69% | 0.61% | 13 | 99.0 / **107** | **467,497** / **495,332** |

- 對照 [ASSETS.md §2](../tech/ASSETS.md) 預算：
  - **幀率（中階 60 fps / 最低 30 fps）**：p50 穩定在 **16.7 ms（60 fps）**，平均 **56.3–57.7 fps**，但 **1% Low 僅 8.3–16.7 fps**。
  - **繪製呼叫（≤ 100 / 幀）**：**已壓線甚至超標**（平均 **98.2–100.5**、尖峰 **106–111**）。
  - **一關整個廚房三角面數（≤ 40,000）**：**嚴重超標 11.6×–12.8×**（實測每幀 **465K–512K** 三角面，含陰影 pass 重複繪製與角色／家具高面數）。
  - 另註：45 秒 `playing-busy` 期間 `LongTask`（單一 JS 任務 > 50 ms）計數均為 **0**，代表週期性的 100–233 ms 掉幀尖峰不是單一卡死 JS 函式，而是 **GPU／合成器／驅動層負載（超高三角面＋4 個 WebGL 分頁同時競爭 M1 GPU）** 所致。

---

## 4. 最慢的三個時刻與原因

### 第 1 名：進入 `1-6` 廚房建立場景與首幀陰影／著色器編譯（**450–467 ms**）
- **實測數據**：
  - CPU 6× 時 `667×375` 最大單幀 **450.0 ms**（Long Task **433 ms**）、`852×393` **466.7 ms**（Long Task **437 ms**）。
  - CPU 4× 時 `249.9–283.3 ms`（Long Task **251–273 ms**）；CPU 1× 仍有 **166.7–183.3 ms**。
- **位置與原因**：
  - 最慢幀出現時 `dc: 2, tris: 223,648`——這是切換到廚房畫面時，`play-view.ts`／`kitchen.ts` 同步建立整張 13×8 廚房與工作站、上傳幾何，加上 WebGL 首幀編譯著色器與渲染 1024×1024 `PCFShadowMap`（`src/client/play/scene/stage.ts`）。
  - 緊接著連續觸發 **6 次同步 `stage.snap()`（`toDataURL('image/png')`）**（合計 **11.4–22.7 ms**、單次最高 **6.3 ms**），且每次拍完把 `this.size` 歸零強迫下一幀重建 canvas 尺寸，導致緊隨其後又出現 `100–150 ms` 的連續頓挫。

### 第 2 名：冷啟動載入 `play-*.js` 與產生環境貼圖（**232 ms Long Task**）
- **實測數據**：CPU 4× 下冷啟動 `homeReady` **547 ms**、共 2 筆 Long Task（最長 **232 ms**，另有 **94 ms**）。
- **位置與原因**：
  - 一次載入並解析 **859.8 KB**（raw）主 JS，其中 Three.js 核心與 addons 佔 **86.6%**。
  - `Stage.lightUp()`（`src/client/play/scene/stage.ts`）在啟動時同步呼叫 `PMREMGenerator.fromScene(new RoomEnvironment(), 0.04)` 烘焙環境貼圖，佔用主執行緒。

### 第 3 名：4 人 `1-6` 忙碌期每幀 **465K–512K** 三角面＋**100–111** draw calls 導致的間歇掉幀（**1% Low 8.3–16.7 fps**）
- **實測數據**：忙碌期 45 秒內反覆出現 1–15 個 **> 100 ms** 幀（最長 **233.3 ms**，出現在 `852×393` CPU 1×）。
- **位置與原因**：
  - `stage.ts` 開啟 1024×1024 `PCFShadowMap`，幾乎所有 mesh 同時 `castShadow = true` 且 `receiveShadow = true`，**每幀等於把整座廚房＋4 位廚師＋客人＋道具算兩次**（進入廚房前 `223K` 面、正式開局瞬間倍增到 `430K–512K` 面）。
  - 單一畫格平均 **98–100 draw calls**、尖峰 **106–111**，在未來加入門、新桌椅、地板分區與更多擺飾（W5／W6）後會更明顯超出預算。

---

## 5. 照效果排序的優化建議

| 優先順序 | 建議方向 | 預期效果 | 風險 | 歸屬（誰能改） |
|---:|---|---|---|---|
| **1** | **降低每幀三角面數與重算陰影的頻率／範圍**（核心瓶頸）：檢查 `kitchen-kit.glb` 與 `chef.glb` 面數（目標廚房總面數 ≤ 40,000，對齊 `ASSETS.md`）；靜態家具改為只 `receiveShadow` 或烘培靜態陰影／角色改圓形假陰影 `blob`，避免每幀雙倍繪製 230K+ 三角面 | **最顯著**：三角面數有望從 ~468K 降至 **< 80K**，大幅改善行動 GPU 發熱、掉電與 1% Low FPS | 中（需確認視覺影子效果） | **Claude Code**（`art/`、`scene/stage.ts`、`scene/kitchen.ts`、`scene/chef.ts`） |
| **2** | **合併靜態幾何／改用 `InstancedMesh` 壓低 draw calls**：地板格、重複流理台、牆面、桌椅、髒盤等改為合併或 instancing，讓目前 98–111 的 draw calls 降回 **≤ 50**，為 W5／W6 新增門、桌椅、擺飾留出空間 | 減少約 **40–60 draw calls / 幀**，降低 CPU 提交與驅動負擔 | 低–中 | **Claude Code**（`scene/kitchen.ts`、`scene/play-view.ts`） |
| **3** | **把 `stage.snap()`（`toDataURL`）移出主畫面 canvas 或預烘離屏小圖**：目前 `snap()` 暫改主 canvas 尺寸並設 `this.size = { w: 0, h: 0, dpr: 0 }`，拍完強制下一幀重新 resize 與重畫；改用獨立離屏小畫布（112×112）或分幀於載入階段預拍，並避免在進入廚房首秒連拍 6 次 | 消除進入廚房首秒 **11–23 ms** 同步卡頓與後續 resize 頓挫（避免新介面食譜欄圖示變多時惡化） | 低 | **Claude Code**（`scene/stage.ts`、`scene/director.ts`） |
| **4** | **進關卡預熱著色器／分散首幀初始化**：在 `loading` 畫面完成前呼叫 `renderer.compile(scene, camera)` 或把重物件建立與陰影首次渲染分到 loading 階段，避免玩家按開始後看到 `250–467 ms` 凍結幀 | 顯著降低 `enter-kitchen` 體感卡頓 | 低 | **Claude Code**（`scene/director.ts`、`scene/stage.ts`） |
| **5** | **動態降級 DPR 與畫質選項**：目前 `MAX_DPR = 1.75`；若實測到連續幾幀 > 33 ms，自動降到 `1.25–1.5` 或關閉抗鋸齒／陰影，保護中低階手機 | 在舊 iPhone／Android 上穩住 ≥ 30 fps | 低 | **Claude Code**（`scene/stage.ts`） |
| **6** | **延遲或拆分 `Three.js` 與非首頁素材（為未來擴張預留）**：目前 `596.7 KB` gzip 遠低於 5 MB 上限，短期不急；但未來若加入 14 位新角色與經典 12 關新場地，應維持 `ASSETS.md §4`「依場地拆 GLB 按需下載」與檢查 `check-size.mjs`（避免把所有新場地塞進同一個 GLB） | 控制冷啟動 `play-*.js` 與首下載量穩定在 ≤ 3 MB 目標內 | 中 | **Claude Code**（`art/`、`scene/assets.ts`、`vite.config.ts`） |
| **7** | **優化 `Overlay` 2D 畫布與 `director` 空閒迴圈**：無 3D 畫面或等待下一關時停止 `requestAnimationFrame`（協作板已列為待確認項），並只在內容變動時重畫 2D 進度環與泡泡（降低高解析手機 2D 畫布合成負擔） | 省電、降發熱、減少低階機合成負擔 | 低 | **Claude**（`scene/overlay.ts`、`ui/`） |

## 6. 結論與後續

- **載入大小完全達標**：**596.7 KB gzip / 5,120 KB 上限（11.7%）**，短期無超標風險。
- **真正需要優先處理的是「三角面數與陰影 pass」＋「draw calls 壓線」**：`1-6` 4 人局平均 **98–100 draw calls（最高 111）** 與 **465K–512K 三角面** 已超過 `ASSETS.md` 目標，在 Claude Code 接上新版角色與 W5 門／桌椅／地板前，建議先處理建議 #1、#2、#3。
- **後續仍需實機驗證**：iPhone Safari、Android Chrome、Messenger 內建瀏覽器的實際幀率、發熱與耗電（`HANDOFF.md §5`）。
