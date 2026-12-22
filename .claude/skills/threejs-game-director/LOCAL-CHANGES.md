# 本專案對這個 skill 的改動

來源：majidmanzarpour/threejs-game-skills（commit def2d5b，MIT）。

- 拿掉 `scripts/probe_asset_credentials.sh`：它會載入使用者的 shell 設定檔，檢查 Tripo、Gemini、ElevenLabs 的 API key。這三個付費生成 skill 本專案沒有安裝，也不接任何 API key。
- 沒有安裝的兄弟 skill：`threejs-3d-generator`、`threejs-image-generator`、`threejs-audio-generator`、`threejs-aaa-vfx-builder`。SKILL.md 提到它們的地方請略過。
- 本專案的模型一律用 Blender 自己做（見 `docs/art/ART_BIBLE.md`），不用 AI 生成 3D、圖片或音效。
