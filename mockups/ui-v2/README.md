# 介面樣張

> 摘要：給宇看版面用的網頁，不會進遊戲，也不會被部署。用遊戲自己的 3D 程式和模型畫，所以看到的就是遊戲會有的樣子。

## 打開
```
npx vite --port 5199
```
`http://localhost:5199/mockups/ui-v2/index.html?screen=lobby`

| 參數 | 說明 |
|---|---|
| `screen` | `lobby`、`menu`、`play`、`result` |
| `level` | `1-4`、`1-6`、`2-6`（要有 `state/` 裡的檔案） |
| `at` | 第幾個時刻，0–5 |
| `tense` | 把一位客人的耐心調低，看紅色 |
| `theme` | `mist`、`yolk`：換主按鈕顏色 |
| `kitchen` | `now`：現在的廚房顏色 |
| `sl`、`sr`、`sb` | 瀏海和 Home 條的寬度 |

## 檢查
`node mockups/ui-v2/check.cjs [667x375]`，要先開上面的伺服器。

## 重建 `.cache/`（不進版本控制）
- `chef-v2.glb`、`cast-v2.json`：分支 `art/chef-v2` 的 GLB 和 `art/presets/cast.json`
- `chefs-new.glb`、`chefs-new.json`：分支 `claude/festive-ritchie-eru18e`，用它的 Blender 腳本匯出
- `npm/package/`：`npm pack @fontsource-variable/chiron-goround-tc@5.3.2` 後解開（OFL 字型）

## 換對局
`node --no-warnings --experimental-transform-types mockups/ui-v2/make-state.ts 1-4 4 26`：讓 4 個機器人真的打一局，存 6 個時刻。
