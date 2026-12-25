# 背景音樂

> 摘要：十一首原創曲：大廳一首、五家店各一首主曲，每家店再一首最後 30 秒的快版。用 CC0 的真樂器錄音離線合成，不是即時電子音。宇 2026-12-25 選定「每一家店一首」。已接進遊戲，播放方式見 [ADR-0050](../../decisions/0050-shop-music.md)。

## 曲目
| 編號 | 用在哪 | 曲風 | 調、速度 | 長度 | 遊戲用大小（AAC 112 kbps） |
|---|---|---|---|---|---|
| 1 開店前的咖啡 | 大廳 | 巴薩諾瓦，鐵琴、長笛、吉他 | F，112 | 68.6 秒 | 966 KB |
| 2 麵團在天上轉 | 街角披薩 | 搖擺小樂團，豎笛、吉他，中段轉小調換撥弦 | G，136 | 56.5 秒 | 803 KB |
| 3 海風補菜 | 港邊自助餐 | 海島風，長笛、木琴 | D，106 | 54.3 秒 | 767 KB |
| 4 巷子裡的熱湯 | 巷口小館 | 五聲音階配輕放克，古箏類撥弦（越南箏）、直笛 | C，94 | 61.3 秒 | 870 KB |
| 5 披薩館換檔 | 最後 30 秒 | 第 2 首升一個全音、加快，加木琴和拍手 | A，168 | 22.9 秒 | 325 KB |

一間店一首，進店才下載那一首，不算進第一次載入的 5 MB。

## 做法
1. `tools/music/bank.py`：把 CC0 錄音整理成樂器庫，量每顆音的音高和音量再校正
2. `tools/music/songs.py`：曲譜和編曲，每個音都寫在程式裡
3. `tools/music/engine.py`：依樂器起音快慢提早下弓、下槌，加人手的鬆緊、小房間殘響、混音、母帶；所有處理都繞圈計算，所以頭尾接得起來
4. `tools/music/render.py` 輸出循環 WAV 和量測，`tools/music/audition.py` 做試聽檔（播完一圈再接回開頭 14 秒，聽得到接點）
5. `tools/music/encode.py`：無損循環轉成 `assets/music/` 的 m4a

```
python3 -I tools/music/bank.py <錄音資料夾> <樂器庫資料夾>
python3 tools/music/render.py <樂器庫資料夾> <WAV 資料夾>
python3 tools/music/audition.py <WAV 資料夾> <試聽資料夾>
python3 tools/music/encode.py <WAV 資料夾> assets/music
```
需要 `numpy`、`scipy`、`soundfile` 和 `ffmpeg`。錄音原檔很大，不放進倉庫。

## 量測
- 響度都是 −16 LUFS（正負 0.2），峰值 −1.8 dBFS 以下（AAC 壓縮前）
- 接點前後兩個取樣的差，五首都小於曲子裡平常的取樣差
- 長音音準偏差最大 13 音分，中位數 5 音分以內
- 手機喇叭聽得到的頻段（400–6,000 Hz），旋律比伴奏大 5.7 到 9.1 dB
- 旋律在正拍上和和弦差半音的地方：第 2、5 首的小調段各有一處經過音，是故意的

量不到的：好不好聽、像不像某一首現成的歌（沒有拿去比對歌曲資料庫）、iPhone 實機播放。

## 來源與授權
樂器錄音全部 CC0 1.0，讀過各庫的 LICENSE：

| 來源 | 版本 | 用到的樂器 |
|---|---|---|
| [sgossner/VCSL](https://github.com/sgossner/VCSL) | c1ea7bc | 鐵琴、木琴、直笛、箏、打擊等 |
| [sgossner/VSCO-2-CE](https://github.com/sgossner/VSCO-2-CE) | 4403009 | 木管、弦樂 |
| [sfzinstruments/karoryfer.sneakybass](https://github.com/sfzinstruments/karoryfer.sneakybass) | cc1a67e | 低音 |
| [sfzinstruments/karoryfer.shinyguitar](https://github.com/sfzinstruments/karoryfer.shinyguitar) | 57243cc | 吉他 |
| [sfzinstruments/karoryfer.big-rusty-drums](https://github.com/sfzinstruments/karoryfer.big-rusty-drums) | f07ce00 | 鼓 |

作曲方法參考兩個 MIT 授權的 skill（[owoevan-dev/music-skill](https://github.com/owoevan-dev/music-skill)、[hanos1987/game-composer-skill](https://github.com/hanos1987/game-composer-skill)），只讀說明，沒有執行裡面的程式，也沒有放進倉庫。`KaleLjl/music-skill` 沒有授權，沒用。旋律、和弦安排和編曲由 Claude Code 譜寫。

## 新增六首的量測（2026-12-25）
全部 −16 LUFS（±0.2）、峰值不超過 −1.8 dBFS，接點落差都比曲子裡一般的取樣落差小。沒有人用耳朵聽過，只有量測。

| 檔名 | 內容 | 秒數 | 手機頻段旋律比伴奏 |
|---|---|---|---|
| `breakfast-shop` | 早安早餐店：長笛短音和鋼琴，撥弦跑八分音符 | 46.45 | +7.1 dB |
| `granny-buffet` | 阿嬤自助餐：吉他主奏，中段弱音小號，低音管回話 | 57.60 | +5.4 dB |
| `bay-buffet-rush` | 港邊自助餐快版 | 28.66 | +5.0 dB |
| `alley-diner-rush` | 巷口小館快版 | 31.48 | +5.1 dB |
| `breakfast-shop-rush` | 早安早餐店快版 | 25.60 | +5.2 dB |
| `granny-buffet-rush` | 阿嬤自助餐快版 | 29.09 | +3.9 dB，偏低，先聽再決定要不要調 |

## 換一首
檔名就是場地代號（`VenueId`），快版加 `-rush`，每首能單獨換。
1. 改 `tools/music/songs.py` 的曲子，跑 `render.py`、`encode.py`（或用別的循環檔，前後各多接 0.25 秒）
2. 把印出來的秒數和速度填進 `src/client/audio/tracks.ts`
3. 來源和授權寫進 [ASSET_REGISTER.md](../ASSET_REGISTER.md)

播放在 `src/client/audio/music.ts`，測試在 `tests/unit/audio/music.test.ts`。整體音量在 `src/client/audio/index.ts` 的 `musicGain`。
