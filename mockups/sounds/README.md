# 音效試聽頁（W16）

讓宇在手機上逐一按按鈕試聽 `src/client/audio/` 的所有音效、持續環境聲與兩首背景音樂。本頁只是試聽工具，音效是否需要調整由宇聽過後決定。

## 特色與設計
- **直接引用遊戲程式**：直接 import `src/client/audio/`（`sfx.ts`、`song.ts`、`voices.ts`、`index.ts`），沒有複製第二份合成程式。之後 W17 補新聲音時，這裡會自動讀 `SFX_NAMES` 產生按鈕。
- **六組分類**：依「客人、廚房、設備、結帳、關卡、選單」分組，每顆按鈕顯示中文名稱、觸發時機與英文鍵名，並附「連續播放這一組」。
- **持續聲音與音樂開關**：切菜、洗盤、滋滋、火焰四種持續聲音，以及大廳音樂、廚房音樂（含衝刺 1.24× 切換）。
- **客人講話聲**：可切換不同客人編號（`#1`–`#12` 或隨機換一位）試聽音高與節奏變化。
- **音量滑桿**：音效音量、音樂音量分開調整。
- **手機友善與隱私**：橫向、直向皆可使用，按鈕至少 44 px；頁面上提醒打開 iPhone 側邊靜音開關。不使用麥克風、不錄音。

## 打包成單一離線 HTML 檔
不需要網路、不需要伺服器，傳到手機用瀏覽器打開即可試聽：

```bash
node mockups/sounds/build.mjs
```

- 輸出路徑：`mockups/sounds/dist/sound-preview.html`
- 實際檔案大小：**46,316 bytes（約 45.2 KB）**
- 產出檔已列在 `mockups/sounds/.gitignore`，不會提交到 Git，也不會進入遊戲建置（`dist/client`）。

## 檢查每個音效都有中文名稱
```bash
node --test mockups/sounds/labels.test.ts
```

若 `SFX_NAMES` 新增了音效但 `labels.ts` 漏寫中文名稱、說明或分組，這項測試會失敗。

## 檔案說明
- `index.html`：頁面結構與 iPhone 靜音開關提醒
- `styles.css`：手機橫向／直向排版與觸控按鈕樣式
- `labels.ts`：`SFX_NAMES` 的六組分類、中文名稱與觸發時機
- `labels.test.ts`：驗證所有 `SFX_NAMES` 皆有對應中文名稱且無過期鍵值
- `main.ts`：直接呼叫 `src/client/audio/` 的試聽引擎與介面互動
- `build.mjs`：用既有的 Vite 將試聽頁打包成單一離線 HTML 檔
- `.gitignore`：忽略產出目錄 `dist/`
