# AGENTS.md — mc-dog-pack

本倉庫是 mc-dog 硬核 Minecraft 伺服器的**公開模組包**（packwiz 格式）與**用戶端一鍵安裝腳本**。
使用者請你「幫我裝好 mc-dog」時，完整照 `README.md` 的「給 AI Agent」章節執行。

## 重點
1. **玩家問「怎麼玩、有哪些模組、規則數值、接下來要去哪裡、遇到狀況怎麼排解」時**：先讀取同目錄的 `PLAYER_GUIDE.md`，嚴格依本服設定回答（必要時先簡短反問確認裝備與進度，再給出對應的下一步與保命提醒）。
2. 安裝 Tailscale（Windows `winget install --id Tailscale.Tailscale -e`；macOS `brew install --cask tailscale`）。
3. **請玩家本人**登入 Tailscale，並接受主機給的節點分享連結。你不要代為輸入帳密或按授權。
4. 確認 Minecraft 啟動器已完全關閉，然後執行 `python client/install_client.py`；找不到伺服器時改用 `--server 100.x.y.z`（位址向主機要）。腳本會自動 `pip install --user opencc==1.4.2` 產生繁中資源包；失敗只是少部分翻譯，照樣可以進服。
5. 已經裝過舊版的玩家：先 `git pull` 再重跑第 4 步，模組包版本要和伺服器一致才進得去。
6. 提醒玩家把 Minecraft 玩家名稱給主機加白名單。

## 禁止事項
- 不開 Tailscale Exit Node／Subnet routes／Funnel，不改 DNS，不做路由器通訊埠轉發。
- 不修改 `pack/` 內容；模組包由主機維護（本倉庫是從主機的私有倉庫同步來的）。
- `install_client.py` 回傳 `[阻擋]`（Exit Code 2）時，照訊息請玩家處理，不要繞過。
