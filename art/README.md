# art/ — 3D 素材原始檔

摘要：所有模型都由 `art/blender/*.py` 在無介面的 Blender 以程式生成，再用 gltfpack 壓縮到 `assets/glb/`。沒有貼圖，顏色全部是頂點色。改顏色不必重建模型。

## 重建
```sh
pip install bpy==5.3.1        # Blender 當 Python 模組
cd art/blender && ./build.sh  # all | char | chefs | dolls | kit | items | foods
```
輸出：`assets/glb/{characters/chef.glb, kitchen/kitchen-kit.glb, kitchen/kitchen-sample.glb, ingredients/items.glb}`、`assets/glb/manifest.json`（節點名、樞紐點、格子尺寸、三角面、大小）、`art/preview/layout.js`。

`char` 是第一代角色，`chefs` 是第二代，`dolls` 是第四版樣品，`foods` 是第四版食材（見 `PROGRESS.md`）。`kit.py` 放基本方塊與場景，`props.py` 放盆栽、設備與擺飾。
只看幾個零件：`python3 kit.py plant_sword bin`（只輸出 `out/kit.glb`）。
`qa.py`（角色）與 `qa_kit.py`（廚房）在建置時自動檢查破面、懸空、超出格子與明暗。

## 預覽
在 repo 根目錄開靜態伺服器（例如 `python3 -m http.server`），打開 `/art/preview/index.html`（換裝＋點地走路＋三個場地）與 `/art/preview/items.html`（食材總表）。預覽頁不是遊戲程式，遊戲程式在 `src/`。

## 顏色怎麼改（場地換皮）
- 廚房與食材的頂點色 COLOR_0 = (AO, 色槽/63, 0)。執行時：`顏色 = 調色盤[round(g*63)] × (0.42 + 0.58×AO)`。
- 零件檔裡沒被遮住的面 COLOR_0.r = 0.26（`kit.py` 的 `OPEN`），整體亮度由它決定；樣張 `kitchen-sample.glb` 仍是 1。
- 廚房調色盤：`kit.py` 的 `VENUES`（cosy 溫馨小廚房、seaside 海邊小屋、night 夜市小攤），色槽名單 `SLOTS`。新場地＝加一組顏色，模型不變。
- 食材調色盤：`items.py` 的 `IPAL`。
- 角色：頂點色直接寫死，換裝顏色由執行時改材質顏色（見 manifest 的 `chef.slots`）。

## 規格
- 單位公尺，Y 朝上（glTF）。一格 0.75 m，檯面高 0.52 m，牆高 1.55 m，半階 0.3 m。
- 模組方塊原點在格子中心地面；`rotations` 0/90/180/270。
- 壓縮：EXT_meshopt_compression + KHR_mesh_quantization（位置是 Uint16，合併幾何前要先轉 Float32）。
- 動畫：程式驅動（idle、走路、端東西），模型沒有骨架。
