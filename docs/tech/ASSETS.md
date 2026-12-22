# ASSETS — 3D 素材流程與預算

> 摘要：素材用 Blender 建模，匯出 GLB（壓縮後）給 Three.js 讀取。因為要在手機與慢網路上跑，面數、貼圖、檔案大小都有預算。下列數字是**初始目標**，3D 樣本實測後再調整。

狀態：草稿 v0.1（2026-12-22）。決定見 [ADR-0006](../decisions/0006-3d-threejs-blender.md)。

## 1. 流程
1. Blender 建模（遵守 [ART_BIBLE.md](../art/ART_BIBLE.md) 統一規則）
2. 角色共用一副骨架；動作做成動作片段（idle、walk、pick、chop…）
3. 匯出 glTF Binary（.glb），套用網格壓縮（meshopt 或 Draco，二選一後全專案統一）
4. 貼圖若需要，轉 KTX2
5. 在專案內的檢查頁載入，確認外觀、動畫、大小
6. 原始 .blend 檔另存（不放進遊戲建置）
7. 登記到 [ASSET_REGISTER.md](../art/ASSET_REGISTER.md)

## 2. 預算（初始目標）
| 項目 | 目標 |
|---|---|
| 單一角色（含帽子、圍裙） | ≤ 5,000 三角面；GLB ≤ 300 KB（壓縮後） |
| 換裝零件 | 每件 ≤ 1,000 三角面 |
| 一關整個廚房 | ≤ 40,000 三角面 |
| 食材（每個狀態） | ≤ 500 三角面 |
| 貼圖 | 盡量不用，以頂點色或小色票貼圖代替；必要時 ≤ 512×512 KTX2 |
| 繪製呼叫（draw calls） | 每幀 ≤ 100 |
| 首次進入大廳下載量 | 目標 ≤ 3 MB；**上限 5 MB**（壓縮後，[ADR-0007](../decisions/0007-platform-interface.md)） |
| 每關額外下載 | ≤ 2 MB |
| 幀率 | 中階手機 60 fps；最低 30 fps |

## 3. 讓手機跑得動的做法
- 材質共用：全專案只用少數幾種材質，靠顏色區分
- 環境光：用 Three.js 內建程式產生的環境貼圖（不用下載 HDR 檔）
- 陰影：角色腳下用圓形假陰影；場景陰影烘焙進頂點色或只開一盞光的低解析陰影
- 像素比上限 2，低階手機自動降到 1.5 或 1
- 相同物件用 instancing（例如重複的地磚、盤子）
- 背景分頁或鎖螢幕時停止渲染

## 4. 載入順序（配合慢網路）
- 先載大廳與角色，再背景預載第一關
- 每關素材分開打包，進關前才下載
- 靜態素材加長期快取與檔名雜湊，第二次進來幾乎不用下載
- 載入畫面也用公仔風格，顯示進度

## 5. 命名與資料夾（初始）
- `assets/src/`：.blend 原始檔
- `assets/glb/characters/`、`assets/glb/kitchen/`、`assets/glb/ingredients/`
- 檔名小寫加連字號，例如 `chef-base.glb`、`stove-round.glb`、`tomato-chopped.glb`

## 6. 待決
- meshopt 或 Draco
- 是否用 `.blend` 版本控制（Git LFS）
- 實測後的預算數值
