# 架構決策紀錄（ADR）

> 摘要：每個重要決定一份檔案，記錄背景、決定、理由與後果。要推翻某個決定時，新增一份 ADR 並把舊的狀態改成「已取代」，不要直接改寫舊檔。

| 編號 | 標題 | 狀態 | 日期 |
|---|---|---|---|
| [0001](0001-hosting-cloudflare.md) | 部署在 Cloudflare（Pages + Workers + Durable Objects + D1） | 已接受 | 2026-12-22 |
| [0002](0002-anonymous-saves.md) | 匿名存檔，不做登入 | 部分由 0024 取代 | 2026-12-22 |
| [0003](0003-tap-to-move-controls.md) | 點擊移動操作 | 已接受 | 2026-12-22 |
| [0004](0004-original-ip-only.md) | 只使用原創 IP | 已接受 | 2026-12-22 |
| [0005](0005-network-robustness.md) | 以弱網路為一級需求 | 已接受 | 2026-12-22 |
| [0006](0006-3d-threejs-blender.md) | 改用 3D（Three.js），素材用 Blender | 已接受 | 2026-12-22 |
| [0007](0007-platform-interface.md) | 第一版就為上架預留路，但只做網頁 | 已接受 | 2026-12-22 |
| [0008](0008-disconnect-keeps-playing.md) | 有人斷線時其他人繼續玩 | 已接受 | 2026-12-23 |
| [0009](0009-scoring-and-personal-records.md) | 總分有扣分，紀錄每個人各自留最佳 | 已接受 | 2026-12-23 |
| [0020](0020-client-stack.md) | 前端用 Vite＋Preact，GLB 用 meshopt | 已接受（AI 代決，可推翻） | 2026-12-23 |
| [0021](0021-move-backdating.md) | 移動起點可往回推，角色互不阻擋 | 已接受（AI 代決，可推翻） | 2026-12-23 |
| [0022](0022-star-ratio-by-stage.md) | 三星門檻依難度階段與人數分開 | 由 0027 取代 | 2026-12-23 |
| [0023](0023-one-worker-for-everything.md) | 前端靜態檔和 API 由同一個 Worker 提供 | 已接受（AI 代決，可推翻） | 2026-12-23 |
| [0024](0024-login-id.md) | 登入用自己取的 ID，沒有密碼 | 已接受 | 2026-12-23 |
| [0025](0025-quiet-audio.md) | 音樂預設關，音效小聲，畫面要能獨立傳達 | 已接受（AI 代決，可推翻） | 2026-12-23 |
| [0026](0026-venues-and-service.md) | 關卡分場地，每個場地有自己的上菜方式 | 由 0027 取代內容 | 2026-12-23 |
| [0027](0027-benchmark-levels-in-sim.md) | 改用基準的 18 關，煮菜與上菜規則重寫 | 已接受（AI 代決，可推翻） | 2026-12-23 |
| [0028](0028-play-client.md) | 瀏覽器畫面放在 `src/client/play/` | 已接受（AI 代決，可推翻） | 2026-12-23 |
| [0029](0029-short-handed-star-lines.md) | 隊友斷線時，星線往「一開始就少人」的那組靠 | 已接受（AI 代決，可推翻） | 2026-12-23 |
| [0030](0030-joining-and-idle-rooms.md) | 進不了房、沒人理的房間怎麼收尾 | 已接受（AI 代決，可推翻） | 2026-12-23 |
| [0040](0040-midgame-join-waits.md) | 開局後才加入的人等下一關 | 採用 | 2026-12-23 |
| [0041](0041-ui-pictures-from-models.md) | 介面的圖用遊戲模型拍，顏色只放一個地方 | 採用 | 2026-12-23 |
| [0043](0043-guest-bubbles.md) | 客人泡泡放在自己的桌上，櫃檯客人排隊只在畫面上 | 採用 | 2026-12-23 |

分支 `build/v1` 新增的 ADR 從 0020 起編號，避免和 main 同時進行的編號相撞。

範本：[template.md](template.md)
