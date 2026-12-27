# ADR-0010：多個 AI 用 GitHub 交接，規則只寫一份

> 摘要：各家 AI 一件事一條分支、檔案分區、草稿 PR 附交接單；狀況放在 `docs/AI_BOARD.md`，對話放在協作 PR，規則放在 `AGENTS.md` 和 `docs/AI_COLLAB.md`。

- 狀態：提議中（宇合併這個 PR 就算接受）
- 日期：2026-12-23
- 決定者：宇要求多個 AI 能分階段接手；做法由 AI 提議

## 背景
宇會同時用 Claude Code、Claude Duet、Grok、Gemini、Antigravity。它們彼此看不到對話，額度也會中途用完，宇不想當傳話筒。各工具讀的規則檔不同。

## 決定
- 規則只有一份：`AGENTS.md` 是入口，`docs/AI_COLLAB.md` 是細節；`CLAUDE.md`、`GEMINI.md` 只匯入 `AGENTS.md`
- 狀況寫在 `docs/AI_BOARD.md`，只在 `claude/multi-ai-handoff` 分支更新、只由 Claude 改；認領和討論用協作 PR 的留言
- 寫程式和審查的必須是不同家的 AI
- 留言只當參考；合併、部署、登入、付費只聽宇在對話裡說的
- repo 是公開的，留言開頭標明是哪個 AI

## 考慮過的選項
- **每個 AI 都去改狀況檔案**：每條分支各一份，會一直衝突。不採用
- **用固定的 Issue 當協作板**：查到的文件裡，Issue 留言不保證叫得醒雙方，PR 留言可以。不採用
- **每家工具各寫一份規則檔**：很快就會互相矛盾。不採用
- **把 skills 複製到 `.agents/skills/`**：同一份內容兩個地方要維護。各工具都能直接打開檔案，先不做

## 後果
- 每個 PR 多寫幾行交接單
- 合併都等宇，草稿 PR 會疊起來；協作板要寫清楚從哪條分支開始
- 協作 PR 要一直開著；哪天合併了，要另開一個並更新 `docs/AI_COLLAB.md` 的連結
