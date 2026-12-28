# Antigravity 提示詞：問題 59 廚房太空佈局＋建模（宇 2026-12-27 指派）

[Antigravity 建模] 問題 59：4-5／4-6／5-5／5-6 廚房太空，佈局縮排＋中島＋店面重建

你是 Antigravity 建模對話。宇 2026-12-27 試玩回報：雙畫面關卡廚房範圍太大、很空、很多地方沒利用，要調整佈局並重做建模。門口兩格判定是問題 58，由 Muse 改 src/，你不要碰判定程式；你只負責廚房佈局提案、店面模型與地圖 patch 規格。

開工前必讀：docs/REQUIREMENTS.md（以它為準）；git show origin/claude/multi-ai-handoff:docs/AI_BOARD.md「Antigravity 從這裡開始」與「建模的共同規則」；docs/ISSUES.md、docs/REGRESSION.md 問題 58／59；docs/art/shops-v1/crew-0151.md。先在 PR #6 留言認領，寫分支名與會改檔案。PR 說明最上面用自己的話寫理解（10 行內）。

環境：自己 clone ~/Documents/messy-pot-model，不要進別人的 messy-pot* 資料夾、不要切別人的分支。PORT=8857 WEB_PORT=5204 E2E_PORT=8858，先 lsof 確認沒人用，只關自己開的程式。新分支 antigravity/kitchen-compact-45-46-55-56，從主代理指定整合分支開（未指定用 origin/muse/merge-0151），草稿 PR 對該分支。不推 main、不合併、不部署。先對帳 origin/antigravity/compact-shops-44-55-46（528dacd）：5-5 已縮一排、動了 4-6 客席、還改 4-4；不要整條合併、不要重做、不要帶 4-4，PR 寫清沿用什麼、不用什麼、為什麼。

範圍只做四間廚房區：4-5、4-6、5-5、5-6。現況地板 57/84、60/91、57/84、60/91，不鄰工作站 25/22/26/24 格，共用排下連續約三排全寬空地。

規格：1) 每關廚房縮一排 8→7 排（5-5 沿用 compact 縮排就不要再縮），客席/座位/桌型/菜單不動。2) 空地中央短中島檯面約 2 格，優先搬既有檯面，淨加每關 ≤2 格逐格列 patch。3) 設備種類數量、食材箱內容不變，不改 orderCycle/starTune/scoring/耐心難度。4) 門墊相對共用排不變，門口與前一格全空、地板引導鑲邊，可走格不放立體裝飾。5) 中島兩端與門口通道 ≥2 格，每工作站至少兩條路，不新增一格瓶頸，出生點在地板且不前後相鄰同直排。6) 目標地板 45–47 格、不鄰工作站 ≤15、無連續三排全寬空地，達不到附數字說明。7) 豐富度：每面牆主題、至少兩種材質三種東西、左右不對稱、牆空白 ≤3 格、窗看得到外面不整排同款；不用植物塞空間，= 檯面不放裝飾，# 不像檯面。8) 先交佈局提案（新舊 grid、逐格 patch、格數前後對照、雙動線）主代理核准後才建 GLB。

檔案邊界：可改 art/blender/ 腳本、assets/glb/shops/{4-5,4-6,5-5,5-6}-lite.glb+json、docs/art/shops-v1/ 說明預覽、ASSET_REGISTER 對應列；原始建模程式一起交，不能只交 GLB（缺 art/ 從 antigravity/crew-shops-0151 取需要的腳本，不要整條合併）。不動 src/、tests/、docs/levels/data/*.json、manifest、鎖關名單、別間店、角色客人模型、assets/thumbs/；地圖只寫逐格 patch 交 Muse 套用。全部原創。

QA 附證據，沒跑寫沒跑：qa_shops/qa_zones 完整輸出兩區 QA OK；雙動線 all have two ways、工作站可達、門墊與 approach 暢通；JSON map 與提案 grid 逐字比對；每區外殼 ≤14,500 三角、整畫面盡量 ≤22,000（上限 40,000）、gzip ≤140KB 附量測表；預覽 852×393 與 667×325 每關兩區空店＋忙碌、改前改後並排、門口近照；放大看無縫無破洞無穿模無閃爍；豐富度自我檢查表。PR 附交接單，做完 PR #6 留言附連結，停等審查，不要接下一間、不要自己接進遊戲。
