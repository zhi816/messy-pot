# 喊話聲試聽

> 摘要：八個角色乘六句喊話的試聽頁和音檔，直接用遊戲的聲音程式做的。聲音改了要重新打包。

```bash
node mockups/emotes/build.mjs --audio
```

- 產出 `docs/playtest/emote-voices.html`（點開就能聽，有「四個人一起喊」「喊到一半警告響」）
- `--audio` 另外產出 `docs/playtest/emote-voices/<角色>.m4a`（八個角色），每段依序是：我來切、給我盤子、快燒焦了、幫我一下、好耶、抱歉；再加 `chorus.m4a`：四個人連喊三輪，音量照遊戲規則壓（同時最多三個出聲）。要有 Google Chrome 和 macOS
- 這些檔不進遊戲建置
