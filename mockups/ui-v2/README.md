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

## 真的遊戲畫面
`real.html?screen=play` 是 `src/` 的介面，固定在同一刻，用來拍修改前後，見 [PROGRESS](../../docs/design/ui-v2/PROGRESS.md)。

## 重拍
新模型到了：先跑 `mockups/ui-v2/fetch-models.sh`，再跑 `node mockups/ui-v2/shots.cjs`，`docs/design/ui-v2/shots/` 的圖全部重拍。廚房和食材跟著 `src/` 的模型走，不必另外抓。

## 檢查
`node mockups/ui-v2/check.cjs [667x375]`，要先開上面的伺服器。

## 重建 `.cache/`（不進版本控制）
- 角色：`mockups/ui-v2/fetch-models.sh`，從 `claude/festive-ritchie-eru18e` 抓最新的 `chefs.glb`、`chefs.json`，用的提交記在 `.cache/chefs.from`
- `npm/package/`：`npm pack @fontsource-variable/chiron-goround-tc@5.3.2` 後解開（OFL 字型）

## 換對局
`node --no-warnings --experimental-transform-types mockups/ui-v2/make-state.ts 1-4 4 44 3165`：讓 4 個機器人真的打一局，存 6 個時刻。最後一個數字是一定要放在第一個的 tick，可以不寫。
現在的檔案：1-4 用 `44 3165`（和結算是同一局），1-6 用 `50 3030`，2-6 用預設。
